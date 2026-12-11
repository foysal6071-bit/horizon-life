package com.sunny.car;

import android.util.Base64;
import org.json.JSONObject;
import java.net.InetAddress;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import okhttp3.WebSocket;
import okhttp3.WebSocketListener;
import okio.ByteString;

/** Internet room transport. The room server is a NAT-safe relay; local UDP remains enabled alongside it. */
final class InternetRoomRelay {
    static final String URL = "wss://horizon-drift-rooms.foysal-8575.workers.dev/ws";
    private final LanPlay owner;
    private final OkHttpClient client = new OkHttpClient.Builder().retryOnConnectionFailure(true).pingInterval(20, java.util.concurrent.TimeUnit.SECONDS).build();
    private final Map<String, InetAddress> addresses = new ConcurrentHashMap<>();
    private final java.util.ArrayDeque<String> pending = new java.util.ArrayDeque<>();
    private volatile WebSocket ws;
    private volatile boolean connected;
    private volatile long lastList;

    InternetRoomRelay(LanPlay owner) { this.owner = owner; }
    void connect() {
        Request req = new Request.Builder().url(URL).build();
        ws = client.newWebSocket(req, new WebSocketListener() {
            @Override public void onOpen(WebSocket socket, Response response) {
                connected = true;
                sendObj(new JSONObjectSafe().putSafe("type", "hello").putSafe("pid", owner.id).putSafe("name", owner.myName));
                synchronized (pending) { while (!pending.isEmpty()) socket.send(pending.removeFirst()); }
                requestRooms();
            }
            @Override public void onMessage(WebSocket socket, String text) {
                try {
                    JSONObject o = new JSONObject(text); String type = o.optString("type", "");
                    if ("rooms".equals(type)) owner.updateInternetRooms(o.optJSONArray("rooms"));
                    else if ("created".equals(type)) owner.internetRoomCreated(o.optString("roomId"));
                    else if ("joined".equals(type)) owner.internetRoomJoined(o.optString("roomId"), o.optString("hostId"));
                    else if ("join_error".equals(type)) owner.internetRoomError(o.optString("reason"));
                    else if ("data".equals(type)) owner.receiveInternet(o.optString("from"), o.optString("data"));
                    else if ("voice".equals(type)) owner.receiveInternetVoice(o.optString("from"), o.optString("data"));
                    else if ("room_closed".equals(type)) owner.internetRoomClosed();
                } catch (Throwable ignored) { }
            }
            @Override public void onMessage(WebSocket socket, ByteString bytes) { }
            @Override public void onFailure(WebSocket socket, Throwable t, Response response) {
                connected = false; owner.internetDisconnected(t == null ? "connection failed" : t.getMessage());
            }
            @Override public void onClosed(WebSocket socket, int code, String reason) { connected = false; }
        });
    }
    boolean isConnected() { return connected && ws != null; }
    synchronized void requestRooms() {
        if (!isConnected()) return;
        long now = System.currentTimeMillis(); if (now - lastList < 1200) return; lastList = now;
        sendObj(new JSONObjectSafe().putSafe("type", "list"));
    }
    void create(int map) { sendObj(new JSONObjectSafe().putSafe("type", "create").putSafe("map", map)); }
    void join(String roomId) { sendObj(new JSONObjectSafe().putSafe("type", "join").putSafe("roomId", roomId)); }
    void leave() { sendObj(new JSONObjectSafe().putSafe("type", "leave")); }
    void sendTo(String peerId, String data) { sendObj(new JSONObjectSafe().putSafe("type", "data").putSafe("to", peerId).putSafe("data", data)); }
    void sendVoice(String peerId, byte[] data, int len) {
        byte[] copy = new byte[len]; System.arraycopy(data, 0, copy, 0, len);
        sendObj(new JSONObjectSafe().putSafe("type", "voice").putSafe("to", peerId).putSafe("data", Base64.encodeToString(copy, Base64.NO_WRAP)));
    }
    String peerFor(InetAddress a) {
        if (a == null) return null;
        for (Map.Entry<String, InetAddress> e : addresses.entrySet()) if (e.getValue().equals(a)) return e.getKey();
        return null;
    }
    InetAddress addressFor(String pid) {
        if (pid == null || pid.isEmpty()) return null;
        InetAddress a = addresses.get(pid); if (a != null) return a;
        try {
            int h = pid.hashCode(); byte[] b = new byte[]{(byte)10, (byte)(1 + ((h >>> 16) & 0x7e)), (byte)(h >>> 8), (byte)(1 + (h & 0xfd))};
            a = InetAddress.getByAddress(b); addresses.put(pid, a); return a;
        } catch (Throwable t) { return null; }
    }
    void sendObj(JSONObject o) {
        String value = o.toString(); WebSocket s = ws;
        if (s != null && connected) s.send(value);
        else synchronized (pending) { if (pending.size() < 32) pending.addLast(value); }
    }
    void close() {
        connected = false; WebSocket s = ws; ws = null;
        if (s != null) s.close(1000, "leave");
        client.dispatcher().executorService().shutdown();
    }
}

/** JSONObject helper that avoids checked exceptions for small protocol messages. */
final class JSONObjectSafe extends JSONObject {
    JSONObjectSafe putSafe(String k, Object v) { try { put(k, v); } catch (Throwable ignored) { } return this; }
}
