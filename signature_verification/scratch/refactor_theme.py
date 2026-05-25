import os
import re

directory = r"C:\Users\mbaey\Desktop\SCHOOL\DEVELOPMENT OF A HYBRID MODEL FOR SIGNATURE VERIFICATION USING DEEP LEARNING APPROACHES\signature_verification\frontend\src\app"

# Fix buttons with violet bg that still use dark text
# Pattern: background: 'var(--accent-primary)', color: 'var(--text-primary)'
# Should be: background: 'var(--accent-primary)', color: '#FFFFFF'

replacements = [
    # Primary buttons: violet bg needs white text
    ("background: 'var(--accent-primary)', color: 'var(--text-primary)'",
     "background: 'var(--accent-primary)', color: '#FFFFFF'"),
    
    # Also fix any gradient buttons
    ("background: 'linear-gradient(90deg, var(--accent-primary), var(--accent-secondary))'",
     "background: 'linear-gradient(135deg, #7C3AED, #A78BFA)'"),
     
    # Fix the sidebar collapse button hover - uses old approach
    ("e.currentTarget.style.color = 'var(--text-primary)'",
     "e.currentTarget.style.color = 'var(--accent-primary)'"),
    
    # Fix capability icon bg to use accent-light instead of bg-input for better lilac feel
    # (keeping as-is since bg-input is already #F9F8FF which is fine)
    
    # Make sure option elements in selects are readable  
    # (select text is var(--text-primary) which is dark - good on light bg)
]

files_changed = 0

for root, _, files in os.walk(directory):
    for filename in files:
        if filename.endswith(".tsx") or filename.endswith(".ts"):
            filepath = os.path.join(root, filename)
            
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            new_content = content
            for old_str, new_str in replacements:
                new_content = new_content.replace(old_str, new_str)

            if new_content != content:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(new_content)
                files_changed += 1
                print(f"  Fixed: {filename}")

print(f"\nTotal files updated: {files_changed}")
