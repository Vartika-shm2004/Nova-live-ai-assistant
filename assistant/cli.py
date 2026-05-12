import sys

from rich.console import Console
from rich.markdown import Markdown
from rich.prompt import Prompt

from .agent import Agent

console = Console()
err_console = Console(stderr=True)

HELP_TEXT = """
Commands:
  /exit, /quit  - Exit the assistant
  /clear        - Clear conversation history
  /memory       - Show stored facts
  /help         - Show this help message
"""


def print_markdown(text: str):
    console.print(Markdown(text))


def show_memory(agent: Agent):
    facts = agent.memory.get_all_facts()
    if not facts:
        console.print("[italic]No facts stored in memory.[/italic]")
        return
    console.print("\n[bold]Stored Facts:[/bold]")
    for key, value in facts.items():
        console.print(f"  \u2022 [cyan]{key}[/cyan]: {value}")
    console.print()


def run_cli():
    agent = Agent()

    console.print(
        "[bold green]\U0001f916 Live AI Assistant[/bold green] - "
        "I can search the web, remember facts, and answer questions.\n"
        "Type [bold]/help[/bold] for available commands.\n"
    )

    while True:
        try:
            user_input = Prompt.ask("[bold blue]You[/bold blue]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[yellow]Goodbye![/yellow]")
            break

        if not user_input.strip():
            continue

        cmd = user_input.strip().lower()

        if cmd in ("/exit", "/quit"):
            console.print("[yellow]Goodbye![/yellow]")
            break
        elif cmd == "/help":
            console.print(HELP_TEXT)
            continue
        elif cmd == "/clear":
            agent.clear_memory()
            console.print("[green]Conversation history cleared.[/green]")
            continue
        elif cmd == "/memory":
            show_memory(agent)
            continue

        console.print("[dim]Thinking", end="")
        try:
            response = agent.run(user_input)
            console.print("\r" + " " * 20 + "\r", end="")
            print_markdown(response)
        except Exception as e:
            err_console.print(f"\r[red]Error: {e}[/red]")


if __name__ == "__main__":
    run_cli()
