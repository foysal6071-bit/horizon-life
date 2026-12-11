from pathlib import Path
root = Path(__file__).resolve().parents[2]
src = Path("app/src/main/java/com/sunny/car")
for name in ("FirebaseRoomRelay.java", "LanPlay.java", "MainActivity.java"):
    p = root / src / name
    if not p.exists():
        print("P2P_DIAG_MISSING", p)
        continue
    lines = p.read_text(encoding="utf-8").splitlines()
    print("P2P_DIAG_BEGIN", name, len(lines))
    if name == "FirebaseRoomRelay.java":
        for i, line in enumerate(lines, 1):
            print(f"P2P_DIAG {name}:{i}: {line}")
    else:
        for i, line in enumerate(lines, 1):
            if any(k in line for k in ("PeerConnection", "IceCandidate", "createOffer", "createAnswer", "setLocalDescription", "setRemoteDescription", "addIceCandidate", "FirebaseRoomRelay", "onIceConnectionChange", "onConnectionChange")):
                lo, hi = max(1, i-3), min(len(lines), i+5)
                for n in range(lo, hi+1):
                    print(f"P2P_DIAG {name}:{n}: {lines[n-1]}")
    print("P2P_DIAG_END", name)
