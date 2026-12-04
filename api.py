import json

# শুধু 4-digit: 0000 থেকে 9999
# f"{i:04d}" মানে → 0 কে "0000" বানায়, 7 কে "0007", 9999 কে "9999"
passwords = [f"{i:04d}" for i in range(10000)]

with open("passwords.json", "w") as f:
    json.dump(passwords, f)

print(f"✅ Total {len(passwords)} passwords (সবগুলো ঠিক 4 digit)")
print(f"🔍 First 5: {passwords[:5]}")
print(f"🔍 Last 5:  {passwords[-5:]}")