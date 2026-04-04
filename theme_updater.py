import io

filepath = r'c:\Users\USER\Desktop\Craft-Cove\templates\products\product_list.html'

with io.open(filepath, 'r', encoding='utf-8') as f:
    text = f.read()

old_vars = '''    /* CSS Variables matching the inspiration */
    :root {
        --cream: var(--paper, #F9F5EE);
        --cream-dark: var(--border-light, #F2E8DE);
        --forest: var(--deep, #4B3621);
        --forest-light: var(--muted, #7A6655);
        --accent-gold: var(--accent, #C46210);
        --text-dark: var(--ink, #2D1E0F);
        --text-muted: var(--muted, #7A6655);
        --border-light: var(--border, #EAD9C8);
        --white: var(--surface, #FFFFFF);
        --radius-lg: 16px;
        --radius-md: 12px;
        --radius-sm: 8px;
        --shadow-sm: var(--shadow-sm, 0 2px 8px rgba(75,54,33,0.08));
        --shadow-md: var(--shadow-md, 0 8px 24px rgba(75,54,33,0.12));
    }'''

new_vars = '''    /* CSS Variables matched to Dark Artisan Theme */
    :root {
        --cream: var(--bg-dark); /* Main background */
        --cream-dark: var(--bg-dark);
        --forest: var(--text-primary);
        --forest-light: var(--text-muted);
        --accent-gold: var(--accent);
        --text-dark: var(--text-primary);
        --text-muted: var(--text-secondary);
        --border-light: var(--border);
        --white: var(--bg-card); /* Card backgrounds */
        --radius-lg: 16px;
        --radius-md: 12px;
        --radius-sm: 8px;
        --shadow-sm: 0 4px 12px rgba(0, 0, 0, 0.3);
        --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.5);
    }'''

# Swap the root variables to match the new global Dark Theme colours
text = text.replace(old_vars, new_vars)

# Fix filter glassmorphism logic matching the dark theme
old_glass = '''    .sidebar {
        position: sticky;
        top: 80px;
        background: rgba(255, 255, 255, 0.4);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        padding: 1.5rem;
        border-radius: var(--radius-md);
        border: 1px solid rgba(255, 255, 255, 0.5);
        box-shadow: var(--shadow-sm);
    }'''

new_glass = '''    .sidebar {
        position: sticky;
        top: 80px;
        background: rgba(26, 26, 26, 0.6);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        padding: 1.5rem;
        border-radius: var(--radius-md);
        border: 1px solid var(--border);
        box-shadow: var(--shadow-sm);
    }'''
text = text.replace(old_glass, new_glass)

# Fix product card colors
old_card_glass = '''    .product-card {
        background: rgba(255, 255, 255, 0.6);
        border-radius: var(--radius-lg);
        padding: 1rem;
        transition: transform 0.3s, box-shadow 0.3s;
        border: 1px solid rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        display: flex;
        flex-direction: column;
    }'''

new_card_glass = '''    .product-card {
        background: var(--bg-card);
        border-radius: var(--radius-lg);
        padding: 1rem;
        transition: transform 0.3s, box-shadow 0.3s;
        border: 1px solid var(--border);
        display: flex;
        flex-direction: column;
    }
    .product-card:hover {
        background: var(--bg-card-hover);
        transform: translateY(-4px);
    }'''
text = text.replace(old_card_glass, new_card_glass)

with io.open(filepath, 'w', encoding='utf-8') as f:
    f.write(text)

print('Updated variables!')