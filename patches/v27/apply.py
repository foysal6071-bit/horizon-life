from pathlib import Path
p = Path("app/src/main/java/com/sunny/car/LanPlay.java")
s = p.read_text(encoding="utf-8")
def rep(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected one match, got {n}")
    s = s.replace(old, new, 1)

rep('static final class Near { String id, name, av = "0";', 'static final class Near { String id, roomId, name, av = "0";', "Near room id")
rep('private volatile boolean running = true; private DatagramSocket sock;', 'private volatile boolean running = true; private DatagramSocket sock; private InternetRoomRelay internet;', "relay field")
rep('p.sock.bind(bind); try { p.sock.setBroadcast(true); p.sock.setSoTimeout(10); } catch (Throwable t) { } p.begin(); return p;', 'p.sock.bind(bind); try { p.sock.setBroadcast(true); p.sock.setSoTimeout(10); } catch (Throwable t) { } p.internet = new InternetRoomRelay(p); p.internet.connect(); p.begin(); return p;', "relay startup")
rep('players[0] = me;\n    }\n    synchronized List<Near> publicRooms()', 'players[0] = me; if (internet != null) internet.create(myMap);\n    }\n    synchronized List<Near> publicRooms()', "room create")
rep('Collections.sort(out, new Comparator<Near>()', 'if (internet != null) internet.requestRooms();\n        Collections.sort(out, new Comparator<Near>()', "room refresh")
rep('i.port = n.port; i.seen = now(); accept(i);', 'i.port = n.port; i.seen = now(); if (internet != null && n.roomId != null) internet.join(n.roomId); accept(i);', "room join")
rep('hp = hostAddr != null ? hostPort : (accepted != null ? accepted.port : 0);', 'hp = hostAddr != null ? hostPort : (accepted != null ? accepted.port : 0); if (internet != null) internet.leave();', "room leave")
rep('if (!running) return; leave(); running = false;', 'if (!running) return; leave(); running = false; if (internet != null) internet.close();', "relay close")
rep('private void sendBytes(byte[] b, int n, InetAddress a, int port) { try { sock.send(new DatagramPacket(b, n, a, port)); } catch (Throwable t) { } }', '''private void sendBytes(byte[] b, int n, InetAddress a, int port) {
        try { String peer = internet == null ? null : internet.peerFor(a); if (peer != null) { internet.sendVoice(peer, b, n); return; } sock.send(new DatagramPacket(b, n, a, port)); } catch (Throwable t) { }
    }''', "voice relay")
rep('    private void reset() {', '''    synchronized void updateInternetRooms(org.json.JSONArray rooms) {
        if (rooms == null) return;
        long t = now();
        for (int i = 0; i < rooms.length(); i++) try {
            org.json.JSONObject o = rooms.getJSONObject(i);
            String host = o.optString("hostId", ""), roomId = o.optString("roomId", "");
            if (host.isEmpty() || roomId.isEmpty() || host.equals(id)) continue;
            Near n = near.get(host); if (n == null) { n = new Near(); n.id = host; near.put(host, n); }
            n.roomId = roomId; n.name = o.optString("name", "Player"); n.roomPlayers = Math.max(1, Math.min(MAX, o.optInt("players", 1)));
            n.roomMap = o.optInt("map", 0); n.publicRoom = true; n.addr = internet.addressFor(host); n.port = PORT; n.seen = t;
        } catch (Throwable ignored) { }
    }
    void internetRoomCreated(String roomId) { error = null; }
    void internetRoomJoined(String roomId, String hostId) { error = null; }
    void internetRoomError(String why) { error = "Online room: " + ("FULL".equals(why) ? "Room full" : "Room not found"); synchronized (this) { accepted = null; } }
    void internetRoomClosed() { if (mySlot >= 0) lost("The room host disconnected"); }
    void internetDisconnected(String why) { if (mySlot >= 0) error = "Internet room disconnected"; }
    void receiveInternet(String from, String msg) {
        InetAddress a = internet == null ? null : internet.addressFor(from); if (a == null || msg == null) return;
        handle(msg, a, PORT); if (dirty) { dirty = false; if (started) pushPeers(); }
    }
    void receiveInternetVoice(String from, String encoded) {
        try { byte[] b = android.util.Base64.decode(encoded, android.util.Base64.NO_WRAP); InetAddress a = internet.addressFor(from); if (a != null && b.length > 5) voiceIn(b, b.length, a, PORT); } catch (Throwable ignored) { }
    }
    private void reset() {''', "internet callbacks")
rep('private void send(String m, InetAddress a, int port) { try { byte[] b = (TAG + "|" + m).getBytes(UTF); sock.send(new DatagramPacket(b, b.length, a, port)); dbgTx++; } catch (Throwable t) { dbgTxErr++; dbgErr = String.valueOf(t.getMessage()); } }', '''private void send(String m, InetAddress a, int port) { try {
        String peer = internet == null ? null : internet.peerFor(a);
        if (peer != null) { internet.sendTo(peer, TAG + "|" + m); dbgTx++; return; }
        byte[] b = (TAG + "|" + m).getBytes(UTF); sock.send(new DatagramPacket(b, b.length, a, port)); dbgTx++;
    } catch (Throwable t) { dbgTxErr++; dbgErr = String.valueOf(t.getMessage()); } }''', "packet relay")
rep('private void broadcast(String m) {\n        for (InetSocketAddress e : extra)', 'private void broadcast(String m) {\n        if (internet != null) internet.requestRooms();\n        for (InetSocketAddress e : extra)', "internet discovery")
rep('try { Thread.sleep(16); } catch (InterruptedException e) { return; } }\n        } });\n        rx.setPriority', 'try { Thread.sleep(internet != null && internet.isConnected() ? 33 : 16); } catch (InterruptedException e) { return; } }\n        } });\n        rx.setPriority', "internet tick rate")
p.write_text(s, encoding="utf-8")

g = Path("app/build.gradle")
gs = g.read_text(encoding="utf-8")
gs = gs.replace("versionCode 133 + runNo", "versionCode 142 + runNo")
if "com.squareup.okhttp3:okhttp" not in gs:
    gs += "\ndependencies { implementation 'com.squareup.okhttp3:okhttp:4.12.0' }\n"
g.write_text(gs, encoding="utf-8")
