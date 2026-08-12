import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, "r") as f:
    content = f.read()

# I want to add `const dict = useDictionary();` to the beginning of each Step component.
# Instead of regex matching the whole signature, I can just match `export function StepX` and find the FIRST `{` that starts the function body.

def insert_dict(text):
    out = ""
    idx = 0
    while True:
        # Find next "export function Step"
        match = re.search(r"export function Step[A-Za-z0-9_]+", text[idx:])
        if not match:
            out += text[idx:]
            break
        
        start_func = idx + match.start()
        out += text[idx:start_func]
        
        # Now find the `{` that starts the body.
        # We need to skip `{` inside the argument list.
        # The argument list starts with `(` right after the function name, and ends with a `)`
        # But wait, there can be nested `()` or `{}` in typescript types.
        # A simpler way: we know the body `{` is always at the end of a line or followed by a newline, or we can just look for `) {`
        # Actually, in this file, the function signature ends with `) {`
        
        body_start_match = re.search(r"\)\s*\{", text[start_func:])
        if body_start_match:
            body_start = start_func + body_start_match.end()
            out += text[start_func:body_start]
            
            # Check if dict is already there
            next_lines = text[body_start:body_start+100]
            if "const dict = useDictionary();" not in next_lines:
                out += "\n  const dict = useDictionary();"
            
            idx = body_start
        else:
            # Should not happen
            idx = start_func + 1
            
    return out

new_content = insert_dict(content)

# Remove any duplicated const dict = useDictionary() if they existed
new_content = re.sub(r'(const dict = useDictionary\(\);\s*){2,}', r'\1', new_content)

with open(filepath, "w") as f:
    f.write(new_content)
