"""
Stock Scout Pro - Unified UI Theme
Modern, clean design system for consistent styling across all modules
"""

import tkinter as tk
from tkinter import ttk

# ═══════════════════════════════════════════════════════════════════════════════
# COLOR PALETTE - Modern Dark Theme
# ═══════════════════════════════════════════════════════════════════════════════

COLORS = {
    # Backgrounds (layered depth)
    'bg_darkest': '#0f1419',      # Deepest background
    'bg_dark': '#1a1f2e',         # Main background
    'bg_medium': '#242d3d',       # Cards/panels
    'bg_light': '#2d3748',        # Elevated elements
    'bg_hover': '#374151',        # Hover states
    
    # Primary accent (Blue-Green gradient feel)
    'primary': '#00d4aa',         # Main accent (teal/mint)
    'primary_hover': '#00f5c4',   # Brighter on hover
    'primary_muted': '#00a88a',   # Subtle variant
    
    # Secondary accents
    'accent_blue': '#3b82f6',     # Links, info
    'accent_purple': '#8b5cf6',   # Special features
    'accent_orange': '#f59e0b',   # Warnings, caution
    'accent_red': '#ef4444',      # Danger, errors
    'accent_green': '#22c55e',    # Success, wins
    
    # Text hierarchy
    'text_primary': '#f1f5f9',    # Main text (bright)
    'text_secondary': '#94a3b8',  # Secondary text
    'text_muted': '#64748b',      # Muted/disabled
    'text_accent': '#00d4aa',     # Highlighted text
    
    # Borders and dividers
    'border': '#374151',          # Default border
    'border_light': '#4b5563',    # Lighter border
    'divider': '#1e293b',         # Section dividers
    
    # Status colors
    'win': '#22c55e',             # Profitable/correct
    'loss': '#ef4444',            # Loss/wrong
    'neutral': '#6b7280',         # Neutral/pending
    'pending': '#f59e0b',         # Awaiting result
}

# ═══════════════════════════════════════════════════════════════════════════════
# FONTS
# ═══════════════════════════════════════════════════════════════════════════════

FONTS = {
    'heading_xl': ('Segoe UI', 24, 'bold'),
    'heading_lg': ('Segoe UI', 18, 'bold'),
    'heading_md': ('Segoe UI', 14, 'bold'),
    'heading_sm': ('Segoe UI', 12, 'bold'),
    'body': ('Segoe UI', 11),
    'body_sm': ('Segoe UI', 10),
    'mono': ('Consolas', 10),
    'mono_sm': ('Consolas', 9),
    'tab': ('Segoe UI', 10, 'bold'),
}

# ═══════════════════════════════════════════════════════════════════════════════
# SPACING
# ═══════════════════════════════════════════════════════════════════════════════

PADDING = {
    'xs': 4,
    'sm': 8,
    'md': 12,
    'lg': 16,
    'xl': 24,
    'xxl': 32,
}

# ═══════════════════════════════════════════════════════════════════════════════
# STYLE CONFIGURATION FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def configure_ttk_styles():
    """Configure ttk styles for a modern look"""
    style = ttk.Style()
    
    # Use clam as base theme (most customizable)
    try:
        style.theme_use('clam')
    except:
        pass
    
    # ─────────────────────────────────────────────────────────────────────────
    # NOTEBOOK (Tabs)
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('TNotebook',
        background=COLORS['bg_dark'],
        borderwidth=0,
        tabmargins=[0, 0, 0, 0]
    )
    
    style.configure('TNotebook.Tab',
        background=COLORS['bg_medium'],
        foreground=COLORS['text_secondary'],
        padding=[16, 10],
        font=FONTS['tab'],
        borderwidth=0
    )
    
    style.map('TNotebook.Tab',
        background=[('selected', COLORS['bg_light']), ('active', COLORS['bg_hover'])],
        foreground=[('selected', COLORS['text_primary']), ('active', COLORS['text_primary'])],
        expand=[('selected', [0, 0, 0, 2])]  # Slight expansion when selected
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # BUTTONS
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('TButton',
        background=COLORS['bg_light'],
        foreground=COLORS['text_primary'],
        padding=[12, 8],
        font=FONTS['body'],
        borderwidth=0
    )
    
    style.map('TButton',
        background=[('active', COLORS['bg_hover']), ('pressed', COLORS['primary_muted'])],
        foreground=[('active', COLORS['text_primary'])]
    )
    
    # Primary button
    style.configure('Primary.TButton',
        background=COLORS['primary'],
        foreground=COLORS['bg_darkest'],
        padding=[16, 10],
        font=FONTS['heading_sm']
    )
    
    style.map('Primary.TButton',
        background=[('active', COLORS['primary_hover']), ('pressed', COLORS['primary_muted'])]
    )
    
    # Danger button
    style.configure('Danger.TButton',
        background=COLORS['accent_red'],
        foreground='white',
        padding=[12, 8]
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # LABELS
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('TLabel',
        background=COLORS['bg_dark'],
        foreground=COLORS['text_primary'],
        font=FONTS['body']
    )
    
    style.configure('Heading.TLabel',
        background=COLORS['bg_dark'],
        foreground=COLORS['text_primary'],
        font=FONTS['heading_lg']
    )
    
    style.configure('Secondary.TLabel',
        background=COLORS['bg_dark'],
        foreground=COLORS['text_secondary'],
        font=FONTS['body_sm']
    )
    
    style.configure('Accent.TLabel',
        background=COLORS['bg_dark'],
        foreground=COLORS['primary'],
        font=FONTS['heading_sm']
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # FRAMES
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('TFrame',
        background=COLORS['bg_dark']
    )
    
    style.configure('Card.TFrame',
        background=COLORS['bg_medium'],
        relief='flat'
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # TREEVIEW (Tables)
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('Treeview',
        background=COLORS['bg_medium'],
        foreground=COLORS['text_primary'],
        fieldbackground=COLORS['bg_medium'],
        borderwidth=0,
        font=FONTS['body_sm'],
        rowheight=28
    )
    
    style.configure('Treeview.Heading',
        background=COLORS['bg_light'],
        foreground=COLORS['text_secondary'],
        font=FONTS['heading_sm'],
        borderwidth=0,
        padding=[8, 6]
    )
    
    style.map('Treeview',
        background=[('selected', COLORS['primary_muted'])],
        foreground=[('selected', COLORS['text_primary'])]
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # ENTRY / COMBOBOX
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('TEntry',
        fieldbackground=COLORS['bg_light'],
        foreground=COLORS['text_primary'],
        borderwidth=1,
        padding=[8, 6]
    )
    
    style.configure('TCombobox',
        fieldbackground=COLORS['bg_light'],
        foreground=COLORS['text_primary'],
        padding=[6, 4],
        arrowsize=12
    )
    
    style.map('TCombobox',
        fieldbackground=[('readonly', COLORS['bg_light'])],
        foreground=[('readonly', COLORS['text_primary'])]
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # SCROLLBAR
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('TScrollbar',
        background=COLORS['bg_light'],
        troughcolor=COLORS['bg_dark'],
        borderwidth=0,
        arrowsize=0
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # PROGRESSBAR
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('TProgressbar',
        background=COLORS['primary'],
        troughcolor=COLORS['bg_light'],
        borderwidth=0,
        thickness=6
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # SEPARATOR
    # ─────────────────────────────────────────────────────────────────────────
    style.configure('TSeparator',
        background=COLORS['border']
    )
    
    return style


def apply_frame_style(frame, style='default'):
    """Apply consistent styling to a tk.Frame"""
    if style == 'card':
        frame.configure(bg=COLORS['bg_medium'])
    elif style == 'dark':
        frame.configure(bg=COLORS['bg_darkest'])
    else:
        frame.configure(bg=COLORS['bg_dark'])


def create_section_header(parent, text, icon=None):
    """Create a styled section header"""
    header_frame = tk.Frame(parent, bg=COLORS['bg_dark'])
    
    label_text = f"{icon} {text}" if icon else text
    label = tk.Label(
        header_frame,
        text=label_text,
        font=FONTS['heading_md'],
        bg=COLORS['bg_dark'],
        fg=COLORS['text_primary']
    )
    label.pack(side=tk.LEFT, pady=(0, 8))
    
    # Subtle underline
    separator = tk.Frame(header_frame, bg=COLORS['border'], height=1)
    separator.pack(fill=tk.X, pady=(0, 12))
    
    return header_frame


def create_card(parent, padding=PADDING['md']):
    """Create a styled card container"""
    card = tk.Frame(
        parent,
        bg=COLORS['bg_medium'],
        padx=padding,
        pady=padding
    )
    return card


def create_button(parent, text, command=None, style='default', icon=None):
    """Create a styled button"""
    btn_text = f"{icon} {text}" if icon else text
    
    if style == 'primary':
        btn = tk.Button(
            parent,
            text=btn_text,
            command=command,
            bg=COLORS['primary'],
            fg=COLORS['bg_darkest'],
            activebackground=COLORS['primary_hover'],
            activeforeground=COLORS['bg_darkest'],
            font=FONTS['heading_sm'],
            relief=tk.FLAT,
            cursor='hand2',
            padx=16,
            pady=8
        )
    elif style == 'danger':
        btn = tk.Button(
            parent,
            text=btn_text,
            command=command,
            bg=COLORS['accent_red'],
            fg='white',
            activebackground='#dc2626',
            activeforeground='white',
            font=FONTS['body'],
            relief=tk.FLAT,
            cursor='hand2',
            padx=12,
            pady=6
        )
    elif style == 'secondary':
        btn = tk.Button(
            parent,
            text=btn_text,
            command=command,
            bg=COLORS['bg_light'],
            fg=COLORS['text_primary'],
            activebackground=COLORS['bg_hover'],
            activeforeground=COLORS['text_primary'],
            font=FONTS['body'],
            relief=tk.FLAT,
            cursor='hand2',
            padx=12,
            pady=6
        )
    else:
        btn = tk.Button(
            parent,
            text=btn_text,
            command=command,
            bg=COLORS['bg_light'],
            fg=COLORS['text_secondary'],
            activebackground=COLORS['bg_hover'],
            activeforeground=COLORS['text_primary'],
            font=FONTS['body_sm'],
            relief=tk.FLAT,
            cursor='hand2',
            padx=10,
            pady=4
        )
    
    return btn


def create_label(parent, text, style='default'):
    """Create a styled label"""
    if style == 'heading':
        return tk.Label(
            parent,
            text=text,
            font=FONTS['heading_lg'],
            bg=COLORS['bg_dark'],
            fg=COLORS['text_primary']
        )
    elif style == 'subheading':
        return tk.Label(
            parent,
            text=text,
            font=FONTS['heading_md'],
            bg=COLORS['bg_dark'],
            fg=COLORS['text_secondary']
        )
    elif style == 'accent':
        return tk.Label(
            parent,
            text=text,
            font=FONTS['heading_sm'],
            bg=COLORS['bg_dark'],
            fg=COLORS['primary']
        )
    elif style == 'muted':
        return tk.Label(
            parent,
            text=text,
            font=FONTS['body_sm'],
            bg=COLORS['bg_dark'],
            fg=COLORS['text_muted']
        )
    else:
        return tk.Label(
            parent,
            text=text,
            font=FONTS['body'],
            bg=COLORS['bg_dark'],
            fg=COLORS['text_primary']
        )


def format_win_loss(value, neutral_threshold=0):
    """Return color for win/loss display"""
    try:
        v = float(value)
        if v > neutral_threshold:
            return COLORS['win']
        elif v < neutral_threshold:
            return COLORS['loss']
        else:
            return COLORS['neutral']
    except:
        return COLORS['text_secondary']


def get_verdict_color(verdict):
    """Get color for verdict text"""
    verdict_lower = str(verdict).lower()
    if 'strong buy' in verdict_lower or 'buy' in verdict_lower:
        return COLORS['win']
    elif 'avoid' in verdict_lower or 'sell' in verdict_lower:
        return COLORS['loss']
    elif 'watch' in verdict_lower:
        return COLORS['pending']
    else:
        return COLORS['text_secondary']
