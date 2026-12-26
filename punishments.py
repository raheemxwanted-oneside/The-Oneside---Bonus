"""??punishboard / ??warnings — reads the Punishment Board channel and feeds the Excel Warning column."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord
from discord.ext import commands

from ..checks import staff_only
from ..theme import style
from ..embeds import COLORS
from ..timeutil import fmt_window, week_window
from ..warnparse import parse_warning_card

log = logging.getLogger(__name__)

SCAN_LIMIT = 1000          # messages read when ??punishboard is run
STARTUP_SCAN_LIMIT = 300   # messages re-read per guild when the bot starts (catches edits made while offline)


class Punishments(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._startup_scanned = False

    # ------------------------------------------------------------- reading
    async def record_message(self, message: discord.Message):
        """Read one Punishment Board message. Returns the parsed warning, or None if it was not a warning card."""
        if message.guild is None:
            return None
        for embed in message.embeds:
            parsed = parse_warning_card(
                embed.title,
                embed.description,
                [(f.name, f.value) for f in embed.fields],
                message.content,
            )
            if parsed is None:
                continue
            await self.bot.db.upsert_warning(  # type: ignore[attr-defined]
                message_id=message.id,
                guild_id=message.guild.id,
                channel_id=message.channel.id,
                case_id=parsed.case_id,
                user_id=parsed.user_id,
                issued_by=parsed.issued_by,
                strike_no=parsed.strike_no,
                reason=parsed.reason,
                removed=parsed.removed,
                removed_by=parsed.removed_by,
                removal_reason=parsed.removal_reason,
                issued_at=int(message.created_at.timestamp()),  # when it was issued, not when edited
            )
            return parsed
        return None

    async def scan_channel(self, channel: discord.abc.Messageable, limit: int) -> tuple[int, int]:
        """Read recent history. Returns (warnings found, of which removed)."""
        found = removed = 0
        async for message in channel.history(limit=limit):
            try:
                parsed = await self.record_message(message)
            except Exception:  # noqa: BLE001
                log.exception("Could not read Punishment Board message %s", message.id)
                continue
            if parsed is not None:
                found += 1
                removed += int(parsed.removed)
        return found, removed

    async def _board_channel_id(self, guild_id: int | None) -> int | None:
        if guild_id is None:
            return None
        settings = await self.bot.db.get_settings(guild_id)  # type: ignore[attr-defined]
        return settings.get("punish_channel_id") if settings else None

    # ----------------------------------------------------------- listeners
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        # Bots post the cards, so (unlike the claim listener) bot authors are NOT skipped here.
        if message.guild is None or not message.embeds:
            return
        if message.channel.id != await self._board_channel_id(message.guild.id):
            return
        try:
            await self.record_message(message)
        except Exception:  # noqa: BLE001
            log.exception("Could not read Punishment Board message %s", message.id)

    @commands.Cog.listener()
    async def on_raw_message_edit(self, payload: discord.RawMessageUpdateEvent) -> None:
        """The board bot edits a card when staff remove the warning, so every edit is re-read."""
        if payload.guild_id is None or payload.channel_id != await self._board_channel_id(payload.guild_id):
            return
        channel = self.bot.get_channel(payload.channel_id)
        if channel is None:
            return
        try:
            message = await channel.fetch_message(payload.message_id)  # type: ignore[union-attr]
            await self.record_message(message)
        except discord.HTTPException:
            log.warning("Could not fetch edited Punishment Board message %s", payload.message_id)
        except Exception:  # noqa: BLE001
            log.exception("Could not re-read edited Punishment Board message %s", payload.message_id)

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        """Catch up after being offline (a removal edited while the bot was down)."""
        if self._startup_scanned:
            return
        self._startup_scanned = True
        for guild in self.bot.guilds:
            channel_id = await self._board_channel_id(guild.id)
            channel = guild.get_channel(channel_id) if channel_id else None
            if channel is None:
                continue
            try:
                await self.scan_channel(channel, STARTUP_SCAN_LIMIT)  # type: ignore[arg-type]
            except discord.HTTPException:
                log.warning("Startup scan of Punishment Board failed in guild %s", guild.id)

    # ------------------------------------------------------------ commands
    @commands.command(name="punishboard")
    @commands.guild_only()
    @staff_only()
    async def punishboard(self, ctx: commands.Context, *, arg: str = "") -> None:
        """??punishboard — make this channel the Punishment Board. `off` stops, `scan` re-reads history."""
        arg = arg.strip().lower()
        db = self.bot.db  # type: ignore[attr-defined]
        if arg in {"off", "stop", "clear"}:
            await db.set_punish_channel(ctx.guild.id, None)
            await ctx.send("Punishment Board is no longer watched. Warnings already read are kept.")
            return
        if arg == "scan":
            current = await self._board_channel_id(ctx.guild.id)
            if not current:
                await ctx.send(f"No Punishment Board yet. Run `{ctx.prefix}punishboard` inside that channel first.")
                return
            channel = ctx.guild.get_channel(current)
            if channel is None:
                await ctx.send("I cannot see the Punishment Board channel anymore.")
                return
        else:
            channel = ctx.channel
            await db.set_punish_channel(ctx.guild.id, channel.id)

        try:
            found, removed = await self.scan_channel(channel, SCAN_LIMIT)  # type: ignore[arg-type]
        except discord.Forbidden:
            await ctx.send("I need **View Channel** and **Read Message History** in that channel.")
            return
        embed = style(discord.Embed(title="⚖️ Punishment Board connected", color=COLORS["accepted"]))
        embed.add_field(name="Channel", value=channel.mention, inline=True)
        embed.add_field(name="Warnings read", value=str(found), inline=True)
        embed.add_field(name="Already removed", value=str(removed), inline=True)
        embed.add_field(
            name="How it works",
            value=(
                "Every new message there is read. A `Warning n/3` card adds **1 warning** to that member's "
                "**Warning** column in the Excel sheet (week it was issued). If staff remove it and the card "
                "is edited to *Removed*, the warning stops counting."
            ),
            inline=False,
        )
        await ctx.send(embed=embed)

    @commands.command(name="warnings")
    @commands.guild_only()
    @staff_only()
    async def warnings(self, ctx: commands.Context, *, args: str = "") -> None:
        """??warnings [last] — warnings the bot read for the bonus week (what goes in the Excel)."""
        weeks_back = 1 if args.strip().lower() in {"last", "previous", "prev"} else 0
        cfg = self.bot.config  # type: ignore[attr-defined]
        start, end = week_window(datetime.now(timezone.utc), cfg.timezone, cfg.week_start_hour, weeks_back)
        rows = await self.bot.db.list_warnings(ctx.guild.id, int(start.timestamp()), int(end.timestamp()))  # type: ignore[attr-defined]
        if not rows:
            await ctx.send(f"No warnings read for {fmt_window(start, end)}.")
            return
        lines = []
        for r in rows[-40:]:
            mark = "✅ removed" if r["status"] == "removed" else "⚠️ counts"
            case = f" · {r['case_id']}" if r["case_id"] else ""
            lines.append(f"<t:{r['issued_at']}:d> <@{r['user_id']}>{case} · {mark}")
        embed = style(discord.Embed(
            title="⚠️ Warnings this week" if not weeks_back else "⚠️ Warnings last week",
            description=f"{fmt_window(start, end)}\n\n" + "\n".join(lines),
            color=COLORS["info"],
        ))
        await ctx.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Punishments(bot))
