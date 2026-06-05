"""
KLSU IDE - Main GUI Application with Full Features
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
import os
from typing import Dict, List

from src.lexer import Lexer
from src.parser import Parser
from src.interpreter import Interpreter, KLSUError
from src.syntax_highlighter import SyntaxHighlighter
from src.window_manager import WindowManager

class KLSUIDEApplication:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Keychain Language Somewhat Understandable Full Colour Coded - KLSU")
        self.root.geometry("1400x800")
        self.root.minsize(900, 600)
        
        self.open_files: Dict[str, str] = {}
        self.current_file = None
        self.current_editor = None
        self.window_manager = WindowManager()
        self.interpreter = None
        
        # UI state
        self.show_interactables = True
        self.show_output = True
        self.show_tabs = True
        self.syntax_highlighting_enabled = True
        
        self.setup_ui()
        self.setup_menu()
        self.setup_keybindings()
    
    def setup_ui(self):
        """Setup main UI layout"""
        # Main container
        main_container = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Left pane - Editor
        left_pane = ttk.Frame(main_container)
        main_container.add(left_pane, weight=4)
        
        # Tabs for open files
        self.notebook = ttk.Notebook(left_pane)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        
        # Right pane - Panels
        right_container = ttk.PanedWindow(self.root, orient=tk.VERTICAL)
        main_container.add(right_container, weight=1)
        
        # Interactables Panel
        self.interactables_frame = ttk.LabelFrame(right_container, text="Interactables", padding=5)
        right_container.add(self.interactables_frame, weight=1)
        
        self.interactables_text = tk.Text(self.interactables_frame, height=10, width=30, bg='#1e1e1e', fg='#00ffff', state=tk.DISABLED)
        self.interactables_text.pack(fill=tk.BOTH, expand=True)
        
        # Output Panel
        self.output_frame = ttk.LabelFrame(right_container, text="Output Console", padding=5)
        right_container.add(self.output_frame, weight=1)
        
        self.output_text = tk.Text(self.output_frame, height=10, width=30, bg='#000000', fg='#00ff00', font=('Courier', 10))
        self.output_text.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.create_new_tab()
    
    def setup_menu(self):
        """Setup menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File Menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New File (Ctrl+N)", command=self.new_file)
        file_menu.add_command(label="Open (Ctrl+O)", command=self.open_file)
        file_menu.add_command(label="Save (Ctrl+S)", command=self.save_file)
        file_menu.add_command(label="Save As (Ctrl+Shift+S)", command=self.save_file_as)
        file_menu.add_command(label="Close Tab (Ctrl+W)", command=self.close_tab)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Edit Menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Undo (Ctrl+Z)", command=self.undo)
        edit_menu.add_command(label="Redo (Ctrl+Shift+Z)", command=self.redo)
        edit_menu.add_separator()
        edit_menu.add_command(label="Select All (Ctrl+A)", command=self.select_all)
        
        # Run Menu
        run_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Run", menu=run_menu)
        run_menu.add_command(label="Run Current Tab (Ctrl+Alt+R)", command=self.run_current)
        run_menu.add_command(label="Debug (Ctrl+R)", command=self.debug)
        run_menu.add_separator()
        run_menu.add_command(label="Stop Execution", command=self.stop_execution)
        
        # View Menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        
        # Submenu for toggles
        view_menu.add_checkbutton(label="Show Interactables Panel", command=self.toggle_interactables, variable=tk.BooleanVar(value=True))
        view_menu.add_checkbutton(label="Show Output Panel", command=self.toggle_output, variable=tk.BooleanVar(value=True))
        view_menu.add_checkbutton(label="Show Tabs Bar", command=self.toggle_tabs, variable=tk.BooleanVar(value=True))
        view_menu.add_checkbutton(label="Enable Syntax Highlighting", command=self.toggle_syntax, variable=tk.BooleanVar(value=True))
        view_menu.add_separator()
        view_menu.add_command(label="Clear Output", command=self.clear_output)
        view_menu.add_command(label="Reset Layout", command=self.reset_layout)
        
        # Help Menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About KLSU", command=self.show_about)
        help_menu.add_command(label="Language Guide", command=self.show_guide)
        help_menu.add_command(label="Keyboard Shortcuts", command=self.show_shortcuts)
    
    def setup_keybindings(self):
        """Setup keyboard shortcuts"""
        self.root.bind('<Control-n>', lambda e: self.new_file())
        self.root.bind('<Control-o>', lambda e: self.open_file())
        self.root.bind('<Control-s>', lambda e: self.save_file())
        self.root.bind('<Control-Shift-S>', lambda e: self.save_file_as())
        self.root.bind('<Control-w>', lambda e: self.close_tab())
        self.root.bind('<Control-Alt-r>', lambda e: self.run_current())
        self.root.bind('<Control-a>', lambda e: self.select_all())
    
    def _on_tab_changed(self, event=None):
        """Update current editor when tab changes"""
        self.current_editor = self.get_current_editor()
        if self.current_editor:
            current_tab = self.notebook.select()
            self.current_file = self.notebook.tab(current_tab, 'text')
    
    def create_new_tab(self, filename: str = None):
        """Create a new editor tab"""
        tab_frame = ttk.Frame(self.notebook)
        
        scrollbar = ttk.Scrollbar(tab_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        text_widget = tk.Text(tab_frame, yscrollcommand=scrollbar.set, font=('Consolas', 11), 
                             bg='#1e1e1e', fg='#e0e0e0', insertbackground='white', undo=True, wrap=tk.WORD)
        text_widget.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=text_widget.yview)
        
        # Bind keys to text widget
        text_widget.bind('<Control-z>', lambda e: self._undo_editor(text_widget))
        text_widget.bind('<Control-Shift-Z>', lambda e: self._redo_editor(text_widget))
        text_widget.bind('<Control-Alt-r>', lambda e: self.run_current())
        text_widget.bind('<Tab>', self._handle_tab_key)
        
        highlighter = SyntaxHighlighter(text_widget)
        text_widget.bind('<KeyRelease>', highlighter.highlight)
        text_widget.bind('<Control-r>', lambda e: highlighter.highlight())
        
        tab_label = filename or f"Untitled-{len(self.open_files) + 1}.klsu"
        self.notebook.add(tab_frame, text=tab_label)
        
        self.open_files[tab_label] = ""
        self.current_file = tab_label
        self.current_editor = text_widget
        
        return text_widget
    
    def get_current_editor(self) -> tk.Text:
        """Get current editor widget"""
        current_tab = self.notebook.select()
        if current_tab:
            tab_frame = self.notebook.nametowidget(current_tab)
            for child in tab_frame.winfo_children():
                if isinstance(child, tk.Text):
                    return child
        return None
    
    def new_file(self):
        """Create new file"""
        self.create_new_tab()
        self.status_var.set("New file created")
    
    def open_file(self):
        """Open KLSU file"""
        filepath = filedialog.askopenfilename(filetypes=[("KLSU files", "*.klsu"), ("All files", "*.*")])
        if filepath:
            try:
                with open(filepath, 'r') as f:
                    content = f.read()
                
                filename = Path(filepath).name
                editor = self.create_new_tab(filename)
                editor.insert('1.0', content)
                self.open_files[filename] = filepath
                self.status_var.set(f"Opened: {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open file: {e}")
    
    def save_file(self):
        """Save current file"""
        editor = self.get_current_editor()
        if editor and self.current_file:
            content = editor.get('1.0', tk.END)
            filepath = self.open_files.get(self.current_file)
            
            if filepath and filepath != "":
                try:
                    with open(filepath, 'w') as f:
                        f.write(content)
                    self.status_var.set(f"Saved: {self.current_file}")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to save file: {e}")
            else:
                self.save_file_as()
    
    def save_file_as(self):
        """Save file with new name"""
        editor = self.get_current_editor()
        if editor:
            filepath = filedialog.asksaveasfilename(defaultextension=".klsu", filetypes=[("KLSU files", "*.klsu"), ("All files", "*.*")])
            if filepath:
                content = editor.get('1.0', tk.END)
                try:
                    with open(filepath, 'w') as f:
                        f.write(content)
                    
                    old_name = self.current_file
                    new_name = Path(filepath).name
                    self.open_files[new_name] = filepath
                    if old_name in self.open_files:
                        del self.open_files[old_name]
                    self.current_file = new_name
                    
                    current_tab = self.notebook.select()
                    self.notebook.tab(current_tab, text=new_name)
                    
                    self.status_var.set(f"Saved as: {new_name}")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to save file: {e}")
    
    def close_tab(self):
        """Close current tab"""
        if self.notebook.tabs():
            current_tab = self.notebook.select()
            tab_name = self.notebook.tab(current_tab, 'text')
            self.notebook.forget(current_tab)
            
            if tab_name in self.open_files:
                del self.open_files[tab_name]
            
            if self.notebook.tabs():
                self.current_file = self.notebook.tab(self.notebook.select(), 'text')
                self.current_editor = self.get_current_editor()
            
            self.status_var.set("Tab closed")
    
    def run_current(self):
        """Run current tab"""
        editor = self.get_current_editor()
        if editor:
            code = editor.get('1.0', tk.END)
            self.output_text.config(state=tk.NORMAL)
            self.output_text.delete('1.0', tk.END)
            self.status_var.set("Executing code...")
            
            try:
                self.execute_klsu(code)
                self.status_var.set("✓ Execution completed successfully!")
            except KLSUError as e:
                self.output_text.insert(tk.END, f"KLSU Error: {e}\n")
                self.status_var.set(f"✗ Error: {e}")
            except Exception as e:
                self.output_text.insert(tk.END, f"Error: {str(e)}\n")
                self.status_var.set(f"✗ Error: {e}")
    
    def debug(self):
        """Debug mode"""
        self.status_var.set("Debug mode (coming soon)")
        messagebox.showinfo("Debug", "Debug mode will be available in the next update!")
    
    def stop_execution(self):
        """Stop execution"""
        self.status_var.set("Execution stopped")
    
    def clear_output(self):
        """Clear output panel"""
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete('1.0', tk.END)
        self.status_var.set("Output cleared")
    
    def toggle_interactables(self):
        """Toggle interactables panel visibility"""
        if self.show_interactables:
            self.interactables_frame.pack_forget()
            self.show_interactables = False
            self.status_var.set("Interactables hidden")
        else:
            self.interactables_frame.pack(fill=tk.BOTH, expand=True)
            self.show_interactables = True
            self.status_var.set("Interactables shown")
    
    def toggle_output(self):
        """Toggle output panel visibility"""
        if self.show_output:
            self.output_frame.pack_forget()
            self.show_output = False
            self.status_var.set("Output panel hidden")
        else:
            self.output_frame.pack(fill=tk.BOTH, expand=True)
            self.show_output = True
            self.status_var.set("Output panel shown")
    
    def toggle_tabs(self):
        """Toggle tabs bar visibility"""
        if self.show_tabs:
            self.notebook.pack_forget()
            self.show_tabs = False
            self.status_var.set("Tabs hidden")
        else:
            self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            self.show_tabs = True
            self.status_var.set("Tabs shown")
    
    def toggle_syntax(self):
        """Toggle syntax highlighting"""
        self.syntax_highlighting_enabled = not self.syntax_highlighting_enabled
        status = "enabled" if self.syntax_highlighting_enabled else "disabled"
        self.status_var.set(f"Syntax highlighting {status}")
    
    def reset_layout(self):
        """Reset layout to default"""
        self.show_interactables = True
        self.show_output = True
        self.show_tabs = True
        self.interactables_frame.pack(fill=tk.BOTH, expand=True)
        self.output_frame.pack(fill=tk.BOTH, expand=True)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.status_var.set("Layout reset to default")
    
    def select_all(self):
        """Select all text in editor"""
        editor = self.get_current_editor()
        if editor:
            editor.tag_add(tk.SEL, "1.0", tk.END)
            editor.mark_set(tk.INSERT, "1.0")
            editor.see(tk.INSERT)
            return 'break'
    
    def _handle_tab_key(self, event):
        """Handle Tab key for indentation"""
        event.widget.insert(tk.INSERT, "  ")
        return 'break'
    
    def execute_klsu(self, code: str):
        """Execute KLSU code"""
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        
        parser = Parser(tokens)
        ast = parser.parse()
        
        def output_callback(text):
            self.output_text.config(state=tk.NORMAL)
            self.output_text.insert(tk.END, str(text) + '\n')
            self.output_text.see(tk.END)
            self.root.update()
        
        def input_callback(prompt):
            result = simpledialog.askstring("Input", prompt)
            return result if result is not None else ""
        
        self.interpreter = Interpreter(output_callback=output_callback,
                                       input_callback=input_callback,
                                       parent_window=self.root)
        self.interpreter.window_manager = self.window_manager
        self.interpreter.execute(ast)
    
    def _undo_editor(self, editor):
        """Undo in editor"""
        try:
            editor.edit_undo()
        except:
            pass
    
    def _redo_editor(self, editor):
        """Redo in editor"""
        try:
            editor.edit_redo()
        except:
            pass
    
    def undo(self):
        """Undo action"""
        editor = self.get_current_editor()
        if editor:
            self._undo_editor(editor)
    
    def redo(self):
        """Redo action"""
        editor = self.get_current_editor()
        if editor:
            self._redo_editor(editor)
    
    def show_about(self):
        """Show about dialog"""
        messagebox.showinfo("About KLSU", 
            "KLSU - Keychain Language Somewhat Understandable\n\n"
            "A beginner-friendly programming language\n"
            "with a powerful Tkinter-based IDE.\n\n"
            "Version 1.0\n"
            "Created for learning and game development")
    
    def show_guide(self):
        """Show language guide"""
        guide = """KLSU Language Quick Guide:

VARIABLES:
  +varName is value
  +count is i;5

PRINT:
  print:Hello_World
  print:v;variableName

INPUT:
  input:name]]]What_is_your_name?
  input:i;age]]]How_old_are_you?

LOOPS:
  |||5
  +-> print:This_repeats_5_times

CONDITIONS:
  if v;age > i;18 then expect'
  +-> print:You_are_an_adult

FUNCTIONS:
  definition of greet is'
  +-> print:Hello_World
  
  run:greet

GUI WINDOWS:
  openWindow:800_by_600_and_My_App
  label:Arial_and_24_and_black_and_Hello
  button:200_by_60_at_100,100
  textbox:Consolas_and_12_and_black_and_#0078d4_and_500x300_and_klsu
  3dElement:cube_and_400_by_400_at_50,50

GAMES:
  game:snake    (launch the built-in Snake game)"""
        
        messagebox.showinfo("Language Guide", guide)
    
    def show_shortcuts(self):
        """Show keyboard shortcuts"""
        shortcuts = """KLSU IDE Keyboard Shortcuts:

FILE OPERATIONS:
  Ctrl+N  - New File
  Ctrl+O  - Open File
  Ctrl+S  - Save File
  Ctrl+Shift+S - Save As
  Ctrl+W  - Close Tab

EDITING:
  Ctrl+Z  - Undo
  Ctrl+Shift+Z - Redo
  Ctrl+A  - Select All

CODE EXECUTION:
  Ctrl+Alt+R - Run Code
  Ctrl+R  - Debug Mode"""
        
        messagebox.showinfo("Keyboard Shortcuts", shortcuts)
    
    def run(self):
        """Start the application"""
        self.root.mainloop()
