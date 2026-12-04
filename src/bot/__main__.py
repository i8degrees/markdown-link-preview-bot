# discord_bot.py:jeff
#

import importlib.util
from importlib.machinery import SourceFileLoader

def load_mod(module_name, file_path):
    # Works even if the target file has a non-standard extension or no extension
    loader = SourceFileLoader(module_name, str(file_path))
    spec = importlib.util.spec_from_loader(module_name, loader)

    if spec is not None:
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        return module
    raise ImportError(f"Could not load script at {file_path}")

util = load_mod("util", "./src/util/util.py")
version = load_mod("version", "./src/util/version.py")

import os
import re

import emoji
import discord
from discord.ext import commands
from dotenv import load_dotenv

# Source any .env found in this directory where this script is located.
load_dotenv()

DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1")
EXPERIMENTAL = os.getenv("EXPERIMENTAL", "False").lower() in ("true", "1")
SUPPRESS_EMBED = os.getenv("SUPPRESS_EMBED", "False").lower() in ("true", "1")
DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN", "")

# Regex pattern to detect standard, short, and shorts YouTube links
YOUTUBE_REGEX = r'(https?://(?:www\.)?youtube\.com/watch\?v=[\w-]+|https?://youtu\.be/[\w-]+|https?://(?:www\.)?youtube\.com/shorts/[\w-]+)'

OEMBED_API_BASE_URL: str = "https://www.youtube.com/oembed"
OEMBED_API_FORMAT: str = "json"

# Always print the bot name and version before setting up the Discord bot link
print(f'{version.__name__} at v{version.__version__}')

# Setup bot intents
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

if DEBUG:
    print(f'DEBUG: {DEBUG}')
    print(f'EXPERIMENTAL: {EXPERIMENTAL}')
    print(f'SUPPRESS_EMBED: {SUPPRESS_EMBED}')

@bot.event
async def on_ready():
    print(f'Bot is logged in as {bot.user.name} ({bot.user.id})')
    print('Listening for YouTube share links...')

@bot.event
async def on_message(message):
    # Ignore messages sent by the bot itself to prevent infinite loops
    if message.author == bot.user:
        return

    # Find ALL occurrences of YouTube links in the message text
    matches = list(re.finditer(YOUTUBE_REGEX, message.content))

    if matches:
        # Optional: Suppress original link embeds to keep chat clean
        if SUPPRESS_EMBED:
            try:
                await message.edit(suppress=True)
            except discord.Forbidden:
                pass

        response_lines = []
        # Process each hyperlink found in the message
        for response_counter, match in enumerate(matches, start=1):
            youtube_url = match.group(0)
            # Format to Discord Markdown: [Title](URL)
            # '<' and '>' prevent Discord from creating default massive embeds
            # for every link
            try:
                res = util.get_youtube_metadata(youtube_url)

                # Discord client does not like parsing Markdown with unicode
                # emojis -- this resolves the emoji parsing bug observed
                title = res.get("title", "Unknown title")
                no_emoji_title = emoji.replace_emoji(title, replace="")
                safe_title = " ".join(no_emoji_title.split())

                # Discord client does not like parsing Markdown with unicode
                # emojis -- this resolves the emoji parsing bug observed
                author = res.get("author_name", "")
                no_emoji_author = emoji.replace_emoji(author, replace="")
                safe_author = " ".join(no_emoji_author.split())
                author_str = f" - by {safe_author}" if author else ""

                markdown_link = f"{response_counter}. [{safe_title}]({youtube_url}){author_str}"

            except util.YouTubeMetadataError as err:
                status_label = err.status_code if err.status_code is not None else "Error"
                markdown_link = (
                    f"{response_counter}. [Could not fetch title]({youtube_url})\n"
                    f"-# Error {status_label} - {err.reason}"
                )

            response_lines.append(markdown_link)

        # Final phase of processing: send the response lines back to the
        # channel in a single message
        if response_lines:
            # Split lines into chunks under 1900 characters to be completely
            # safe
            message_chunks = util.split_response_lines(response_lines, limit=1900)
            # Send the chunks out sequentially
            for index, chunk in enumerate(message_chunks):
                if DEBUG:
                    print(f"Sending chunk {index + 1}:\n{chunk}")

                # Use standard reply for the first chunk, and normal channel
                # sends for overflows
                if index == 0:
                    await message.reply(chunk, mention_author=False)
                else:
                    await message.channel.send(chunk)

    # Crucial to let other bot commands function normally
    await bot.process_commands(message)

if __name__ == "__main__":
    if len(DISCORD_BOT_TOKEN) < 1:
        print("ERROR: DISCORD_BOT_TOKEN is not set. Please set it in the .env file.")
    else:
        bot.run(DISCORD_BOT_TOKEN)
