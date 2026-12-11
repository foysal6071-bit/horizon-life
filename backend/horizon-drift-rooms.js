import { DurableObject } from 'cloudflare:workers';

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === '/health') return Response.json({ ok: true, service: 'horizon-drift-rooms' });
    if (url.pathname !== '/ws' || request.headers.get('Upgrade') !== 'websocket') return new Response('Horizon Drift online rooms');
    const id = env.ROOM_HUB.idFromName('global-lobby-v1');
    return env.ROOM_HUB.get(id).fetch(request);
  }
};

export class RoomHub extends DurableObject {
  constructor(ctx, env) { super(ctx, env); this.sessions = new Map(); this.rooms = new Map(); }
  async fetch(request) {
    const pair = new WebSocketPair(), client = pair[0], server = pair[1];
    server.accept();
    const sid = crypto.randomUUID();
    this.sessions.set(sid, { ws: server, pid: '', name: 'Player', roomId: '' });
    server.addEventListener('message', e => this.onMessage(sid, e.data));
    server.addEventListener('close', () => this.remove(sid));
    server.addEventListener('error', () => this.remove(sid));
    server.send(JSON.stringify({ type: 'connected', sid }));
    return new Response(null, { status: 101, webSocket: client });
  }
  send(s, obj) { try { if (s?.ws?.readyState === WebSocket.OPEN) s.ws.send(JSON.stringify(obj)); } catch {} }
  roomList() {
    return [...this.rooms.values()].filter(r => r.members.size > 0).map(r => ({
      roomId: r.id, hostId: r.hostId, name: r.name, map: r.map,
      players: r.members.size, max: 5, started: !!r.started
    }));
  }
  publishRooms() { const payload = { type: 'rooms', rooms: this.roomList() }; for (const s of this.sessions.values()) this.send(s, payload); }
  onMessage(sid, raw) {
    const s = this.sessions.get(sid); if (!s || typeof raw !== 'string' || raw.length > 12000) return;
    let m; try { m = JSON.parse(raw); } catch { return; }
    if (m.type === 'hello') {
      const pid = String(m.pid || '').slice(0, 64); if (!pid) return;
      s.pid = pid; s.name = String(m.name || 'Player').slice(0, 24);
      this.send(s, { type: 'hello_ok', pid }); this.send(s, { type: 'rooms', rooms: this.roomList() }); return;
    }
    if (!s.pid) return;
    if (m.type === 'list') { this.send(s, { type: 'rooms', rooms: this.roomList() }); return; }
    if (m.type === 'create') {
      if (s.roomId) return;
      const id = crypto.randomUUID().replace(/-/g, '').slice(0, 12);
      const r = { id, hostId: s.pid, name: s.name, map: Math.max(0, Math.min(2, Number(m.map) || 0)), members: new Set([s.pid]), started: false };
      this.rooms.set(id, r); s.roomId = id;
      this.send(s, { type: 'created', roomId: id, hostId: s.pid, slot: 0 }); this.publishRooms(); return;
    }
    if (m.type === 'join') {
      if (s.roomId) this.leaveRoom(s);
      const r = this.rooms.get(String(m.roomId || ''));
      if (!r || r.members.size >= 5) { this.send(s, { type: 'join_error', reason: !r ? 'NOT_FOUND' : 'FULL' }); return; }
      r.members.add(s.pid); s.roomId = r.id;
      this.send(s, { type: 'joined', roomId: r.id, hostId: r.hostId });
      const host = [...this.sessions.values()].find(x => x.pid === r.hostId);
      this.send(host, { type: 'member_joined', pid: s.pid, name: s.name }); this.publishRooms(); return;
    }
    if (m.type === 'leave') { this.leaveRoom(s); this.publishRooms(); return; }
    if (m.type === 'data' || m.type === 'voice') {
      const r = this.rooms.get(s.roomId); if (!r || !r.members.has(s.pid)) return;
      const to = String(m.to || '*');
      for (const other of this.sessions.values()) {
        if (other.pid === s.pid || other.roomId !== s.roomId) continue;
        if (to !== '*' && other.pid !== to) continue;
        this.send(other, { type: m.type, from: s.pid, data: m.data });
      }
    }
  }
  leaveRoom(s) {
    const r = this.rooms.get(s.roomId); if (!r) { s.roomId = ''; return; }
    r.members.delete(s.pid); s.roomId = '';
    if (r.members.size === 0 || r.hostId === s.pid) {
      for (const pid of r.members) {
        const member = [...this.sessions.values()].find(x => x.pid === pid);
        if (member) { member.roomId = ''; this.send(member, { type: 'room_closed' }); }
      }
      this.rooms.delete(r.id);
    }
  }
  remove(sid) { const s = this.sessions.get(sid); if (!s) return; this.leaveRoom(s); this.sessions.delete(sid); this.publishRooms(); }
}
