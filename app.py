"""
AI Coding Assistant TUI - A Claude Code-like interface for Ollama
"""
from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, VerticalScroll
from textual.widgets import Header, Footer, Static, Input, OptionList, Button, Label
from textual.widgets.option_list import Option
from textual.screen import ModalScreen
from textual.binding import Binding
from textual import work

from rich.markdown import Markdown

from llm_client import OllamaClient


class MessageWidget(Static):
    """A widget to display a chat message."""
    
    def __init__(self, role: str, content: str, **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self.content = content
        self.role_display = "You:" if role == "user" else "Assistant:"
        
    def compose(self) -> ComposeResult:
        yield Static(self.role_display, classes="message-role")
        yield Static(Markdown(self.content), classes="message-content")
    
    def on_mount(self):
        self.add_class("message")
        if self.role == "user":
            self.add_class("user-message")
        else:
            self.add_class("assistant-message")
    
    def update_content(self, content: str):
        """Update the message content (for streaming)."""
        self.content = content
        try:
            content_widget = self.query_one(".message-content", Static)
            content_widget.update(Markdown(content))
        except Exception:
            pass


class ModelSelectScreen(ModalScreen[str]):
    """Modal screen for selecting a model."""
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
    ]
    
    def __init__(self, models: list[str], current_model: str):
        super().__init__()
        self.models = models
        self.current_model = current_model
    
    def compose(self) -> ComposeResult:
        with Container(id="model-dialog"):
            yield Label("Select Model", id="model-title")
            yield OptionList(
                *[Option(model, id=model) for model in self.models],
                id="model-list"
            )
    
    def on_mount(self):
        # Highlight current model
        option_list = self.query_one("#model-list", OptionList)
        for i, model in enumerate(self.models):
            if model == self.current_model:
                option_list.highlighted = i
                break
    
    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(str(event.option.id))
    
    def action_cancel(self) -> None:
        self.dismiss(self.current_model)


class ChatApp(App):
    """Main TUI Application."""
    
    CSS_PATH = "styles.tcss"
    TITLE = "AI Assistant"
    
    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit", show=True, priority=True),
        Binding("ctrl+l", "clear_chat", "Clear", show=True),
        Binding("ctrl+o", "change_model", "Model", show=True),
        Binding("escape", "focus_input", "Focus", show=False),
    ]
    
    def __init__(self):
        super().__init__()
        self.llm = OllamaClient()
        self.is_generating = False
        self.current_response_widget: MessageWidget | None = None
        self.message_counter = 0
    
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        
        with Container(id="app-container"):
            with VerticalScroll(id="chat-scroll"):
                yield Vertical(id="chat-log")
            
            with Container(id="input-container"):
                yield Input(placeholder="Message...", id="input-box")
        
        yield Static("", id="status-bar")
        yield Footer()
    
    async def on_mount(self):
        self.query_one("#input-box").focus()
        await self.check_ollama_status()
        self.show_welcome()
    
    async def check_ollama_status(self):
        status_bar = self.query_one("#status-bar", Static)
        
        if await self.llm.check_connection():
            models = await self.llm.list_models()
            model_list = ", ".join(models[:3]) + ("..." if len(models) > 3 else "")
            status_bar.update(f"[green]Connected[/green] | {self.llm.model} | Models: {model_list}")
        else:
            status_bar.update("[red]Disconnected[/red] - Run: ollama serve")
    
    def show_welcome(self):
        chat_log = self.query_one("#chat-log")
        
        welcome = Static(
            "[bold]AI Coding Assistant[/bold]\n\n"
            "Enter - Send | Ctrl+L - Clear | Ctrl+O - Model | Ctrl+C - Quit\n\n"
            f"Model: [dim]{self.llm.model}[/dim]",
            classes="welcome-message"
        )
        chat_log.mount(welcome)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if not self.is_generating:
            self.send_message_action()
    
    def send_message_action(self):
        if self.is_generating:
            return
            
        input_box = self.query_one("#input-box", Input)
        message = input_box.value.strip()
        
        if not message:
            return
        
        input_box.value = ""
        
        chat_log = self.query_one("#chat-log")
        for widget in chat_log.query(".welcome-message"):
            widget.remove()
        
        self.message_counter += 1
        user_msg = MessageWidget(role="user", content=message, id=f"msg-{self.message_counter}")
        chat_log.mount(user_msg)
        
        self.message_counter += 1
        self.current_response_widget = MessageWidget(
            role="assistant", 
            content="_Thinking..._",
            id=f"msg-{self.message_counter}"
        )
        chat_log.mount(self.current_response_widget)
        
        scroll = self.query_one("#chat-scroll")
        scroll.scroll_end(animate=False)
        
        self.generate_response(message)
    
    @work(exclusive=True, thread=True)
    def generate_response(self, message: str):
        import asyncio
        
        self.is_generating = True
        
        async def do_generate():
            try:
                full_response = ""
                
                async for chunk in self.llm.chat(message):
                    full_response += chunk
                    
                    if self.current_response_widget:
                        self.call_from_thread(
                            self.current_response_widget.update_content,
                            full_response
                        )
                        
            except Exception as e:
                error_msg = f"**Error:** {str(e)}\n\nMake sure Ollama is running."
                if self.current_response_widget:
                    self.call_from_thread(
                        self.current_response_widget.update_content,
                        error_msg
                    )
            finally:
                self.is_generating = False
                self.current_response_widget = None
        
        asyncio.run(do_generate())
    
    def action_clear_chat(self):
        chat_log = self.query_one("#chat-log")
        chat_log.remove_children()
        self.llm.clear_history()
        self.message_counter = 0
        
        welcome = Static(
            "[bold]AI Coding Assistant[/bold]\n\n"
            "Enter - Send | Ctrl+L - Clear | Ctrl+O - Model | Ctrl+C - Quit\n\n"
            f"Model: [bold]{self.llm.model}[/bold]",
            classes="welcome-message"
        )
        chat_log.mount(welcome)
    
    def action_focus_input(self):
        self.query_one("#input-box").focus()
    
    async def action_change_model(self):
        models = await self.llm.list_models()
        if models:
            def on_model_selected(selected: str) -> None:
                if selected:
                    self.llm.set_model(selected)
                    self.llm.clear_history()  # Clear history when changing model
                    # Clear chat and show new model
                    self.action_clear_chat()
                    # Update status bar synchronously
                    status_bar = self.query_one("#status-bar", Static)
                    status_bar.update(f"[green]Connected[/green] | [bold]{selected}[/bold]")
                    self.notify(f"Switched to {selected}")
            
            self.push_screen(ModelSelectScreen(models, self.llm.model), on_model_selected)
        else:
            self.notify("No models found")


if __name__ == "__main__":
    app = ChatApp()
    app.run()
