"""??bonuspanel buttons. Every answer is private to the person who tapped."""
from __future__ import annotations

from types import SimpleNamespace

import discord

from .embeds import build_leaderboard_embed, build_top_embed


class BonusPanelView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)  # keeps working after a restart

    async def _reply(self, interaction: discord.Interaction, kind: str) -> None:
        if interaction.guild is None:
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        reports = interaction.client.get_cog("Reports")  # type: ignore[attr-defined]
        who = SimpleNamespace(author=interaction.user, guild=interaction.guild)
        if kind == "me":
            embed = await reports.me_embed(who)
        else:
            label, build = ("Top 15", build_top_embed) if kind == "top" else ("Leaderboard", build_leaderboard_embed)
            d = await reports._board(who, "", label)
            everyone = d.pop("everyone")
            embed = build(d.pop("title"), d.pop("window_text"), everyone[:15], **d)
        await interaction.followup.send(embed=embed, ephemeral=True)

    @discord.ui.button(label="My Bonus", emoji="💰", style=discord.ButtonStyle.danger, custom_id="oneside:bonus:me")
    async def my_bonus(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._reply(interaction, "me")

    @discord.ui.button(label="Top Kills", emoji="🏆", style=discord.ButtonStyle.secondary, custom_id="oneside:bonus:top")
    async def top_kills(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._reply(interaction, "top")

    @discord.ui.button(label="Leaderboard", emoji="📊", style=discord.ButtonStyle.secondary, custom_id="oneside:bonus:lb")
    async def leaderboard(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._reply(interaction, "lb")
