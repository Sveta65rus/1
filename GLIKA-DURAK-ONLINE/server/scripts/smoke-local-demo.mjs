import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { WebSocket } from "ws";

const port = 18787;
const base = `http://127.0.0.1:${port}`;
const wsBase = `ws://127.0.0.1:${port}/ws`;
const child = spawn("npm", ["run", "dev:local"], {
  env: { ...process.env, DURAK_PORT: String(port) },
  stdio: ["ignore", "pipe", "pipe"],
  detached: process.platform !== "win32",
});
let output = "";
child.stdout.on("data", (chunk) => { output += chunk.toString(); });
child.stderr.on("data", (chunk) => { output += chunk.toString(); });

async function waitForHealth() {
  for (let attempt = 0; attempt < 60; attempt += 1) {
    if (child.exitCode !== null) throw new Error(`Demo server exited early:\n${output}`);
    try {
      const response = await fetch(`${base}/health`);
      if (response.ok) return;
    } catch {}
    await delay(500);
  }
  throw new Error(`Demo server did not become healthy:\n${output}`);
}

function connect(playerToken) {
  const socket = new WebSocket(`${wsBase}?token=${encodeURIComponent(`Bearer ${playerToken}`)}`);
  const messages = [];
  const waiters = [];
  socket.on("message", (data) => {
    const message = JSON.parse(data.toString());
    messages.push(message);
    for (let index = waiters.length - 1; index >= 0; index -= 1) {
      if (waiters[index].predicate(message)) {
        const waiter = waiters.splice(index, 1)[0];
        clearTimeout(waiter.timer);
        waiter.resolve(message);
      }
    }
  });
  return {
    socket,
    messages,
    waitFor(predicate) {
      const existing = messages.find(predicate);
      if (existing) return Promise.resolve(existing);
      return new Promise((resolve, reject) => {
        const waiter = { predicate, resolve, reject, timer: setTimeout(() => {
          const index = waiters.indexOf(waiter);
          if (index >= 0) waiters.splice(index, 1);
          reject(new Error("Timed out waiting for WebSocket message"));
        }, 5000) };
        waiters.push(waiter);
      });
    },
  };
}

let player1;
let player2;
try {
  await waitForHealth();
  player1 = connect("demo-player-1");
  player2 = connect("demo-player-2");
  await Promise.all([
    new Promise((resolve, reject) => { player1.socket.once("open", resolve); player1.socket.once("error", reject); }),
    new Promise((resolve, reject) => { player2.socket.once("open", resolve); player2.socket.once("error", reject); }),
  ]);
  player1.socket.send(JSON.stringify({ type: "join", roomId: "demo-room" }));
  const joined1 = await player1.waitFor((message) => message.type === "room.joined");
  player2.socket.send(JSON.stringify({ type: "join", roomId: "demo-room" }));
  const joined2 = await player2.waitFor((message) => message.type === "room.joined");
  const latest1 = await player1.waitFor((message) =>
    (message.type === "room.state" || message.type === "room.joined") && message.version >= joined2.version,
  );
  const initialView = latest1.view;
  if (initialView.attackerId !== "demo-player-1") throw new Error("Demo player 1 should start as attacker");
  const attackCard = initialView.you.hand[0];
  if (!attackCard) throw new Error("Attacker has no cards to play");

  player1.socket.send(JSON.stringify({
    type: "action",
    roomId: "demo-room",
    commandId: "smoke-attack-1",
    expectedVersion: latest1.version,
    action: { type: "attack", cardId: attackCard.id },
  }));

  const player2State = await player2.waitFor((message) =>
    message.type === "room.state" && message.view?.table?.length === 1,
  );
  const player1State = await player1.waitFor((message) =>
    message.type === "room.state" && message.view?.table?.length === 1,
  );
  if (player2State.view.you.hand.some((card) => card.id === attackCard.id)) {
    throw new Error("Private card leak: attacker card appeared in defender hand");
  }
  if (player1State.view.you.hand.some((card) => card.id === attackCard.id)) {
    throw new Error("Played card remained in attacker's hand");
  }
  process.stdout.write("PASS: local demo server started with PostgreSQL\n");
  process.stdout.write("PASS: two authenticated demo players joined the same room\n");
  process.stdout.write("PASS: attack action reached both clients in real time\n");
  process.stdout.write("PASS: private hands remained isolated\n");
} finally {
  player1?.socket.close();
  player2?.socket.close();

  const signalProcessTree = (signal) => {
    if (child.exitCode !== null || child.signalCode !== null) return;
    try {
      if (process.platform === "win32") child.kill(signal);
      else process.kill(-child.pid, signal);
    } catch (error) {
      if (error.code !== "ESRCH") throw error;
    }
  };

  const exited = new Promise((resolve) => {
    if (child.exitCode !== null || child.signalCode !== null) return resolve();
    child.once("exit", resolve);
  });
  signalProcessTree("SIGTERM");
  const stopped = await Promise.race([
    exited.then(() => true),
    delay(5000).then(() => false),
  ]);
  if (!stopped) {
    signalProcessTree("SIGKILL");
    await Promise.race([exited, delay(1000)]);
  }
}
