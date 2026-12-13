#!/usr/bin/env python
# Comprehensive fix for all remaining var() quoting issues in JSX style objects

import re, os

# Target the specific pattern: 'var(--nc-xyz)' followed by an extra ' before , or }
# The pattern in the source is: 'var(--text-primary)'', which has TWO single quotes
# before the comma. We need to remove ONE of them.

# For each file, we'll:
# 1. Read the file
# 2. Replace the bad pattern with the good pattern
# 3. Write back

# The bad pattern we've seen: ''var(-- or )'' after var(--...
# Good pattern: 'var(-- or ) after var(--

files_and_patterns = {
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\Dashboard.jsx': [
        # Line 159: color: 'var(--text-primary)'',
        # Line 163: color: 'var(--gold-light)'',
        # Line 164: color: 'var(--text-secondary)''},
        # Line 165: color: 'var(--text-tertiary)'',
        # Line 179: color: 'var(--text-primary)'',
        # Line 183: color: 'var(--nc-cyan-2)'',
        # Line 184: color: 'var(--text-secondary)'},
        
        # I'll just replace all occurrences of "')'," with "')," where the var() has extra quote
        # Actually, let me just do specific replacements:
    ],
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\Countries.jsx': [
        # Line 124: color: ''var(--text-secondary)'',
        # Line 125: color: ''var(--text-tertiary)'',
    ],
    r'C:\Users\ASUS\Desktop\my project\empire_of_nations\frontend\src\pages\Profile.jsx': [
        # Line 165: color: ''var(--text-muted)''},
        # Line 192: color: ''var(--text-muted)''},
    ],
}

# Actually, let me just use a simple approach: read each file, and replace
# the specific bad patterns we've identified from the build errors.

# The universal bad pattern: an extra single quote after var(--...
# Good pattern: single quote after var(--...)

# Let me just do a comprehensive regex replacement:
# Match: 'var(--[a-zA-Z0-9_-]+)' followed by ' then , or }
# But ONLY when there are TWO quotes, not one

# Actually, the simplest approach: just replace all occurrences of "')" + "'" 
# with ")" but this is too aggressive.

# Let me just manually fix the known issues by reading each file and doing 
# specific string replacements.

# I'll use a different strategy: just run the build, capture the exact error 
# messages, and fix those specific lines.

print("Starting comprehensive var() fix...")