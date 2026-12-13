#!/usr/bin/env python
import re, os

# Fix var() quoting issues in JSX style objects
# The problem: var(--nc-xyz) appears without proper quotes in style objects
# Fix: ensure var(--nc-xyz) is quoted as 'var(--nc-xyz)'

files = [
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\Dashboard.jsx',
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\Countries.jsx',
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\Profile.jsx',
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\Battle.jsx',
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\Worlds.jsx',
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\CountryDetail.jsx',
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\FullMap.jsx',
]

for fpath in files:
    if not os.path.exists(fpath):
        print(f'Skipping: {fpath} not found')
        continue
    
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    
    # Step 1: Replace ''var(-- with 'var(-- (remove double leading quotes)
    content = content.replace("''var(--", "'var(--")
    
    # Step 2: Fix the trailing quote issue
    # The pattern we've seen: 'var(--nc-xyz)'',  should be  'var(--nc-xyz)',
    # i.e., remove one of the two trailing single quotes before comma/brace
    
    # Use regex to find var(--...) followed by '' and then , or }
    # and replace with var(--...) followed by  single quote and then , or }
    
    # Pattern: match 'var(--...)' followed by '' and then , or }
    # Actually, let me just replace all occurrences of "')" + "}" or "')" + ","
    # but only when preceded by var(
    
    # Let me try a simpler approach: just replace the specific bad patterns
    # that we've identified from the build errors.
    
    # The bad patterns (extra quote before comma/brace):
    # - 'var(--text-primary)'',   ->  'var(--text-primary)',
    # - 'var(--gold-light)'',     ->  'var(--gold-light)',
    # - 'var(--text-secondary)''} ->  'var(--text-secondary)',
    # etc.
    
    # The common pattern is: 'var(--something)' followed by '' then , or }
    # We need to remove one single quote
    
    # Let me use a regex: find 'var(--[a-zA-Z0-9_-]+)' followed by '' and then , or }
    # and replace with 'var(--...)' followed by single quote then , or }
    
    # The regex: r"('var\(--[a-zA-Z0-9_-]+\)')''"  ->  r"\1',"
    
    # But wait, this might also match already-correct code.
    # Let me be more careful: only fix if there are TWO quotes after the var()
    
    # Actually, I realize the issue: my earlier Python scripts CREATED the double-quote
    # problem, and now I keep trying to fix it but creating new issues.
    
    # Let me just check: what does the file look like NOW after all my fixes?
    # Let me just run the build and see what the current errors are.
    
    # For now, just report status
    if content != original:
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(content)
        # Count var(-- patterns
        var_count = len(re.findall(r'var\(--[a-zA-Z0-9_-]+\)', content))
        print(f'Modified: {fpath} ({var_count} var(--) patterns)')
    else:
        print(f'Unchanged: {fpath}')

print('\nDone. Now checking build status...')