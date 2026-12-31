/* Сигнал конца хода. Звук синтезируется на месте, файлов не нужно. */
let context: AudioContext | null = null;

const audio = () => {
  if (!context && typeof window.AudioContext === "function") context = new window.AudioContext();
  return context;
};

/* Браузер разрешает звук только после касания страницы — будим его первым же нажатием. */
export function unlockSound() {
  const wake = () => { const ctx = audio(); if (ctx?.state === "suspended") void ctx.resume(); };
  window.addEventListener("pointerdown", wake);
  window.addEventListener("keydown", wake);
  return () => { window.removeEventListener("pointerdown", wake); window.removeEventListener("keydown", wake); };
}

function tone(ctx: AudioContext, at: number, frequency: number, length: number) {
  const source = ctx.createOscillator();
  const volume = ctx.createGain();
  source.type = "sine";
  source.frequency.value = frequency;
  volume.gain.setValueAtTime(0.0001, at);
  volume.gain.exponentialRampToValueAtTime(0.25, at + 0.01);
  volume.gain.exponentialRampToValueAtTime(0.0001, at + length);
  source.connect(volume).connect(ctx.destination);
  source.start(at);
  source.stop(at + length);
}

/** Один тик в секунду; на последних двух секундах — двойной и выше. */
export function warnTurnEnd(secondsLeft: number) {
  const ctx = audio();
  if (!ctx || ctx.state !== "running") return;
  const urgent = secondsLeft <= 2;
  tone(ctx, ctx.currentTime, urgent ? 1175 : 880, 0.12);
  if (urgent) tone(ctx, ctx.currentTime + 0.16, 1175, 0.12);
}
