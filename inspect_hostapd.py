with open("hostapd_vap", "rb") as f:
    data = f.read()

target = b"authentication/association"
idx = 0
while True:
    idx = data.find(target, idx)
    if idx == -1:
        break
    print(f"Found at {hex(idx)}")
    start = max(0, idx - 100)
    end = min(len(data), idx + 200)
    print("Context:", repr(data[start:end]))
    idx += len(target)
