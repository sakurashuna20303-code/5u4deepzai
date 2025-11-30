// python_loader.js
// This script loads Pyodide and attempts to run the bundled Python game file (tank_4.0.py)
// Note: A proper pygame-wasm / SDL build must be available (pygame.js + pygame.wasm).
// Place them in the same folder as index.html or update the loader to point to correct URLs.

const PROGRESS = document.getElementById("progress");
const RUN_BTN = document.getElementById("run-btn");
let pyodide = null;
let pyodideReady = false;

async function loadPyodideAndPackages() {
  PROGRESS.innerText = " (downloading Pyodide...)";
  // Load Pyodide from official CDN
  const pyodideUrl = "https://cdn.jsdelivr.net/pyodide/v0.23.4/full/pyodide.js";
  if (!window.loadPyodide) {
    await import(pyodideUrl);
  }
  PROGRESS.innerText = " (initializing Pyodide...)";
  pyodide = await loadPyodide({ indexURL : "https://cdn.jsdelivr.net/pyodide/v0.23.4/full/" });
  PROGRESS.innerText = " (pyodide ready)";
  pyodideReady = true;
}

async function fetchText(url){
  const r = await fetch(url);
  if (!r.ok) throw new Error("Failed to fetch "+url);
  return await r.text();
}

async function startGame(){
  if (!pyodideReady) {
    RUN_BTN.innerText = "Đang tải...";
    await loadPyodideAndPackages();
  }
  PROGRESS.innerText = " (loading game file)";
  try {
    const code = await fetchText("tank_4.0.py");
    // Try to provide a simple environment for SDL/pygame if available.
    // If pygame-wasm runtime isn't present, the Python code will error with a helpful message.
    try {
      await pyodide.runPythonAsync(`
import sys
print("Python runtime OK. Sys platform:", sys.platform)
`);
    } catch(e){
      console.error(e);
    }
    // inject a helper that maps a HTML canvas to a pygame display if pygame-wasm exposes it.
    // The user must provide a pygame.js that exposes a global "pygame" or uses Emscripten FS.
    // We'll try to run the game source as-is.
    PROGRESS.innerText = " (executing game...)";
    await pyodide.runPythonAsync(code);
    PROGRESS.innerText = " (game executed)";
  } catch(err){
    console.error(err);
    PROGRESS.innerText = " (error)";
    alert("Không thể chạy game trong trình duyệt vì thiếu runtime pygame-wasm hoặc do giới hạn Pyodide.\n\nXem README để biết cách cài đặt pygame.js / pygame.wasm hoặc chạy game offline với Python+Pygame trên máy của bạn.");
  }
}

// auto-start attempt: but keep button as manual trigger
loadPyodideAndPackages().catch(e=>{ console.error(e); PROGRESS.innerText='(failed to load Pyodide)'; });

// expose for button
window.startGame = startGame;
