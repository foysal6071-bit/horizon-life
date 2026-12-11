import os
root=os.environ["PROJECT_DIR"]
p=os.path.join(root,"app/src/main/java/com/sunny/car/LanPlay.java")
s=open(p,encoding="utf-8").read()
repls=[
("static final int PORT = 47777, MAX = 6, NAME_MAX = 12;","static final int PORT = 47777, MAX = 5, NAME_MAX = 12;"),
('static final class Near { String id, name, av = "0"; int color; boolean busy, invited; InetAddress addr; int port; long seen; }','static final class Near { String id, name, av = "0"; int color, roomPlayers = 1, roomMap; boolean busy, invited, publicRoom; InetAddress addr; int port; long seen; }'),
("volatile boolean hosting; volatile int mySlot = -1, map; volatile int color;","volatile boolean hosting; volatile boolean publicRoom; volatile int mySlot = -1, map; volatile int color;"),
('    synchronized void invite(String who, int myMap) {','''    synchronized void createPublicRoom(int myMap) {
        if (mySlot >= 0 || started) return;
        hosting = true; publicRoom = true; mySlot = 0; map = myMap; accepted = null; invite = null;
        Player me = new Player(); me.slot = 0; me.name = myName; me.color = color; me.id = id; players[0] = me;
    }
    synchronized List<Near> publicRooms() {
        long t = now(); List<Near> out = new ArrayList<>();
        for (Near n : near.values()) if (n.publicRoom && t - n.seen <= SEEN_TTL && !n.id.equals(id)) out.add(n);
        Collections.sort(out, new Comparator<Near>() { public int compare(Near a, Near b) { return a.name.compareToIgnoreCase(b.name); } });
        return out;
    }
    synchronized void joinPublicRoom(Near n) {
        if (n == null || !n.publicRoom || mySlot >= 0) return;
        Invite i = new Invite(); i.id = n.id; i.name = n.name; i.addr = n.addr; i.port = n.port; i.seen = now(); accept(i);
    }
    synchronized void invite(String who, int myMap) {'''),
("hosting = false; mySlot = -1; started = false;","hosting = false; publicRoom = false; mySlot = -1; started = false;"),
('broadcast("H|" + id + "|" + myName + "|" + color + "|" + (started || (mySlot > 0) ? 1 : 0) + "|" + myAvHash);','broadcast("H|" + id + "|" + myName + "|" + color + "|" + (started || (mySlot > 0) ? 1 : 0) + "|" + myAvHash + "|" + (hosting && publicRoom ? 1 : 0) + "|" + players().size() + "|" + map);'),
('q.name = clean(f[2]); q.color = Integer.parseInt(f[3]); q.busy = f[4].equals("1"); q.av = f.length >= 6 ? f[5] : "0"; avWant.put(q.id, q.av);','q.name = clean(f[2]); q.color = Integer.parseInt(f[3]); q.busy = f[4].equals("1"); q.av = f.length >= 6 ? f[5] : "0"; q.publicRoom = f.length >= 7 && f[6].equals("1"); q.roomPlayers = f.length >= 8 ? Math.max(1, Math.min(MAX, Integer.parseInt(f[7]))) : 1; q.roomMap = f.length >= 9 ? Integer.parseInt(f[8]) : 0; avWant.put(q.id, q.av);'),
('Player p = byId(f[1]); boolean asked = invites.containsKey(f[1]);','Player p = byId(f[1]); boolean asked = invites.containsKey(f[1]) || publicRoom;')
]
for a,b in repls:
 if a not in s: raise SystemExit("LanPlay pattern missing: "+a[:100])
 s=s.replace(a,b,1)
open(p,"w",encoding="utf-8").write(s)
p=os.path.join(root,"app/src/main/java/com/sunny/car/MainActivity.java")
s=open(p,encoding="utf-8").read()
method=r'''    void p2pRooms(final FrameLayout g, final float dn) {
        goOnline();
        final android.app.Dialog dlg = new android.app.Dialog(this, android.R.style.Theme_Translucent_NoTitleBar);
        final FrameLayout shade = new FrameLayout(this); shade.setBackgroundColor(0xE60B0E14);
        final LinearLayout card = new LinearLayout(this); card.setOrientation(LinearLayout.VERTICAL); card.setPadding((int)(20*dn),(int)(16*dn),(int)(20*dn),(int)(16*dn));
        card.setBackground(lobbyPanel(dn,0xF2191D26,0xF2141820,18)); card.setElevation(16*dn);
        TextView heading = lobbyText("P2P ROOMS",16,Color.WHITE,true); heading.setLetterSpacing(0.08f); card.addView(heading,new LinearLayout.LayoutParams(-1,(int)(30*dn)));
        TextView sub = lobbyText("Rooms on your current Wi-Fi / hotspot",10,0xFF9AA5B5,false); card.addView(sub,new LinearLayout.LayoutParams(-1,(int)(22*dn)));
        final RoomBtn create = new RoomBtn(dn,12,R.drawable.ic_room_invite,18,"CREATE ROOM",14); create.stylePrimary();
        LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(-1,(int)(40*dn)); cp.topMargin=(int)(8*dn); card.addView(create,cp);
        final TextView status = lobbyText("Searching for rooms…",11,0xFF9AA5B5,false); status.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams stp = new LinearLayout.LayoutParams(-1,(int)(30*dn)); stp.topMargin=(int)(5*dn); card.addView(status,stp);
        final LinearLayout list = new LinearLayout(this); list.setOrientation(LinearLayout.VERTICAL);
        android.widget.ScrollView scroll = new android.widget.ScrollView(this); scroll.setFillViewport(false); scroll.addView(list);
        card.addView(scroll,new LinearLayout.LayoutParams(-1,(int)(190*dn)));
        final RoomBtn close = new RoomBtn(dn,12,R.drawable.ic_room_close,16,"CLOSE",13); close.styleChip();
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(-1,(int)(36*dn)); clp.topMargin=(int)(8*dn); card.addView(close,clp);
        FrameLayout.LayoutParams cpl = new FrameLayout.LayoutParams((int)(440*dn),-2,Gravity.CENTER); shade.addView(card,cpl);
        dlg.setContentView(shade); dlg.setCancelable(true); dlg.getWindow().setLayout(-1,-1); dlg.getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_FULLSCREEN); dlg.show();
        final Handler refresh = new Handler(); final boolean[] alive = {true};
        final Runnable update = new Runnable() { public void run() {
            if (!alive[0] || lan == null) return;
            java.util.List<LanPlay.Near> rooms = lan.publicRooms(); list.removeAllViews();
            if (rooms.isEmpty()) status.setText("No rooms found yet. Create one or wait for a host.");
            else status.setText(rooms.size()+" room"+(rooms.size()==1?"":"s")+" found");
            for (final LanPlay.Near room : rooms) {
                LinearLayout row = new LinearLayout(MainActivity.this); row.setGravity(Gravity.CENTER_VERTICAL); row.setPadding((int)(9*dn),(int)(5*dn),(int)(5*dn),(int)(5*dn)); row.setBackground(lobbyPanel(dn,0x1CFFFFFF,0x1CFFFFFF,10));
                LinearLayout info = new LinearLayout(MainActivity.this); info.setOrientation(LinearLayout.VERTICAL);
                TextView nm = lobbyText(room.name+"'s room",12,Color.WHITE,true); info.addView(nm);
                String[] maps = {"Horizon Valley","Low Poly Drift","Highway"}; String mapName = room.roomMap>=0 && room.roomMap<maps.length ? maps[room.roomMap] : "Track";
                TextView meta = lobbyText(room.roomPlayers+"/"+LanPlay.MAX+" players  •  "+mapName,10,0xFF9AA5B5,false); info.addView(meta);
                row.addView(info,new LinearLayout.LayoutParams(0,-2,1f));
                final RoomBtn join = new RoomBtn(dn,11,R.drawable.ic_room_check,15,"JOIN",12); join.styleGreen();
                join.setEnabled(room.roomPlayers < LanPlay.MAX); join.setAlpha(room.roomPlayers < LanPlay.MAX ? 1f : 0.45f);
                row.addView(join,new LinearLayout.LayoutParams((int)(92*dn),(int)(34*dn)));
                join.setOnClickListener(new View.OnClickListener(){ public void onClick(View v){ if(lan==null)return; lan.joinPublicRoom(room); alive[0]=false; refresh.removeCallbacks(update); dlg.dismiss(); lobbyRoom(g,dn); }});
                LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(-1,-2); rp.bottomMargin=(int)(6*dn); list.addView(row,rp);
            }
            refresh.postDelayed(this,650);
        }};
        create.setOnClickListener(new View.OnClickListener(){ public void onClick(View v){ if(lan==null)return; lan.createPublicRoom(sp.getInt("map_idx",0)); alive[0]=false; refresh.removeCallbacks(update); dlg.dismiss(); lobbyRoom(g,dn); }});
        close.setOnClickListener(new View.OnClickListener(){ public void onClick(View v){ dlg.dismiss(); }});
        dlg.setOnDismissListener(new android.content.DialogInterface.OnDismissListener(){ public void onDismiss(android.content.DialogInterface d){ alive[0]=false; refresh.removeCallbacks(update); }});
        refresh.post(update);
    }

'''
needle='    void lobbyRoom(final FrameLayout g, final float dn) {'
if needle not in s: raise SystemExit("MainActivity insertion point missing")
s=s.replace(needle,method+needle,1)
needle='        fr.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { lobbyRoom(g, dn); } });'
button=needle+r'''
        TextView p2p = lobbyText("P2P Rooms", 12f, 0xFFF2F5FA, true); p2p.setGravity(Gravity.CENTER_VERTICAL); p2p.setSingleLine(true); p2p.setBackground(lobbyChip(dn));
        p2p.setPadding((int)(12*dn),0,(int)(8*dn),0); p2p.setCompoundDrawablePadding((int)(8*dn));
        android.graphics.drawable.Drawable p2pi = getResources().getDrawable(R.drawable.ic_room_invite,getTheme()), p2pc = getResources().getDrawable(R.drawable.ic_lobby_chevron,getTheme());
        p2pi.setBounds(0,0,(int)(17*dn),(int)(17*dn)); p2pc.setBounds(0,0,(int)(14*dn),(int)(14*dn)); p2p.setCompoundDrawables(p2pi,null,p2pc,null);
        FrameLayout.LayoutParams p2pl = new FrameLayout.LayoutParams(PLAYW,(int)(34*dn),Gravity.BOTTOM|Gravity.END); p2pl.setMargins(0,0,M,TOP+(int)(134*dn)); ui.addView(p2p,p2pl);
        p2p.setOnClickListener(new View.OnClickListener(){ public void onClick(View v){ p2pRooms(g,dn); }});'''
if needle not in s: raise SystemExit("MainActivity button point missing")
s=s.replace(needle,button,1)
open(p,"w",encoding="utf-8").write(s)
