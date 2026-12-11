# Horizon Drift — Firebase P2P setup

**Firebase project:** `horizon-drift-14591`  
**Android package ID:** `com.horizon.drift`

## One-time Firebase setup

1. Firebase Console → **Build → Realtime Database** → **Create Database**. Select **us-central1** so the app's configured URL matches `https://horizon-drift-14591-default-rtdb.firebaseio.com`. If you choose another region, update `DATABASE_URL` in `FirebaseRoomRelay.java` and rebuild.
2. Firebase Console → **Authentication → Sign-in method** → enable **Anonymous**.
3. Realtime Database → **Rules** → paste the contents of [firebase/database.rules.json](firebase/database.rules.json) and publish.
4. Install the new APK on two or more phones and test Online P2P Rooms.

You can also deploy the rules with Firebase CLI from the repository root after authenticating: `firebase deploy --only database`.

## Traffic design

Firebase carries only room discovery, join/leave, and WebRTC offer/answer/ICE signaling. Game state, chat protocol and voice packets use direct WebRTC DataChannels between the host and players; they are not written to Realtime Database. The room is limited to five players.

**Network limitation:** this build uses a public STUN server and no TURN relay. Some mobile-carrier NATs will block direct P2P connections; those networks will need a TURN service, which may have a separate cost.
