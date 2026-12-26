"""Help dropdown."""
from __future__ import annotations

import discord

from .embeds import HELP_SECTIONS, build_help_section


class HelpSelect(discord.ui.Select):
    def __init__(self, prefix: str) -> None:
        options = [
            discord.SelectOption(label=name, value=key, emoji=icon, description=blurb)
            for key, icon, name, blurb in HELP_SECTIONS
        ]
        super().__init__(placeholder="Select the type of help…", options=options, custom_id="oneside:help")
        self.prefix = prefix

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            embed=build_help_section(self.prefix, self.values[0]), ephemeral=True
        )


class HelpView(discord.ui.View):
    def __init__(self, prefix: str) -> None:
        super().__init__(timeout=None)  # keeps working after a restart
        self.add_item(HelpSelect(prefix))
