"""TEKSCAN Enterprise QC — Server Flask Single-Port + Ngrok Tunnel (Akses Internet Publik & LAN).

Menjalankan seluruh aplikasi TEKSCAN (UI Web Enterprise QC + API Deteksi YOLO11m 6 Kelas +
Klasifikasi ResNet50 7 Kelas + Analitik QC) dalam SATU port (default: 5000) dan otomatis
membuka tunnel publik HTTPS melalui Ngrok agar dapat diakses dari HP atau laptop mana pun.

Cara menjalankan:
    python tekscan/backend/flask_ngrok.py
    python tekscan/backend/flask_ngrok.py --port 5000 --no-ngrok
"""
from __future__ import annotations

import argparse
import os
import socket
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from flask import Flask, Response, jsonify, request
from flask_cors import CORS

_BACKEND_DIR = Path(__file__).resolve().parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from engine import Engine, decode_image  # type: ignore

MAX_BYTES = 8 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_BYTES + 1024 * 1024
CORS(app, resources={r"/*": {"origins": "*"}})

_ENGINE: Optional[Engine] = None
_ENGINE_ERR: Optional[str] = None
_NGROK_URL: Optional[str] = None


def _get_engine() -> Engine:
    global _ENGINE, _ENGINE_ERR
    if _ENGINE is None:
        model_dir = Path(os.environ.get("MODEL_DIR", str(_BACKEND_DIR / "models")))
        try:
            _ENGINE = Engine(model_dir)
            _ENGINE_ERR = None
        except Exception as exc:
            _ENGINE_ERR = str(exc)
            raise
    return _ENGINE


def _detect_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


@app.after_request
def _add_headers(resp: Response) -> Response:
    resp.headers["ngrok-skip-browser-warning"] = "true"
    return resp


@app.get("/health")
def health() -> Any:
    try:
        eng = _get_engine()
        info = eng.info()
        return jsonify({
            "status": "ok",
            "server": "flask+ngrok",
            "model_mode": "real",
            "yolo_variant": "YOLO11m",
            "public_url": _NGROK_URL,
            "lan_url": f"http://{_detect_lan_ip()}:{os.environ.get('FLASK_PORT', '5000')}",
            "models": {
                "yolo": info["yolo"].get("file"),
                "resnet": info["resnet"].get("file"),
            },
            "classes": info["classes"],
            "load_time_ms": info["load_time_ms"],
        })
    except Exception as exc:
        return jsonify({"status": "error", "error": str(exc)}), 503


@app.post("/predict")
def predict() -> Any:
    if "file" not in request.files:
        return jsonify({"error": "Field 'file' tidak ditemukan."}), 400
    f = request.files["file"]
    ctype = (f.mimetype or "").lower()
    if ctype and ctype not in ALLOWED_TYPES:
        return jsonify({"error": f"Tipe berkas '{ctype}' tidak didukung. Gunakan JPG, PNG, atau WEBP."}), 415

    data = f.read(MAX_BYTES + 1)
    if not data:
        return jsonify({"error": "Berkas kosong."}), 400
    if len(data) > MAX_BYTES:
        return jsonify({"error": "Berkas lebih dari 8 MB."}), 413

    try:
        img = decode_image(data)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    model = request.args.get("model", "yolo").strip().lower()
    if model not in ("yolo", "resnet", "both"):
        model = "yolo"

    try:
        eng = _get_engine()
        res: Dict[str, Any] = eng.predict(img, model=model, annotate=True, demo=False)
        return jsonify(res)
    except Exception as exc:
        return jsonify({"error": f"Gagal memproses inferensi: {exc}"}), 500


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>TEKSCAN Enterprise QC — Flask + Ngrok (YOLO11m & ResNet50)</title>
<style>
  @keyframes gradientShift {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
  }
  @keyframes scanLaser {
    0% { top: 0%; }
    50% { top: 96%; }
    100% { top: 0%; }
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
  body {
    min-height: 100vh; color: #0f172a;
    background: radial-gradient(at 0% 0%, rgba(37,99,235,.13), transparent 50%),
                radial-gradient(at 100% 100%, rgba(168,85,247,.12), transparent 50%), #f8fafc;
  }
  /* LOGIN GATE */
  #authGate {
    min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px;
    background: linear-gradient(125deg, #0b1120 0%, #172554 42%, #312e81 75%, #0f172a 100%);
    background-size: 220% 220%; animation: gradientShift 14s ease infinite;
  }
  .authCard {
    width: 100%; max-width: 440px; background: rgba(255,255,255,.95); backdrop-filter: blur(18px);
    border-radius: 20px; padding: 28px; box-shadow: 0 24px 50px rgba(0,0,0,.45);
  }
  .authCard h1 { font-size: 1.5rem; font-weight: 800; background: linear-gradient(90deg,#1d4ed8,#7c3aed); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 6px; }
  .authCard p { font-size: .84rem; color: #475569; margin-bottom: 16px; }
  .field { margin-bottom: 12px; }
  .field label { display: block; font-size: .78rem; font-weight: 600; color: #334155; margin-bottom: 4px; }
  .field input, .field select { width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid #cbd5e1; font-size: .88rem; }
  .btnGrad {
    width: 100%; border: none; padding: 11px 16px; border-radius: 11px; color: #fff; font-weight: 700; cursor: pointer;
    background: linear-gradient(135deg, #2563eb 0%, #7c3aed 60%, #db2777 100%); font-size: .9rem;
    box-shadow: 0 8px 20px -4px rgba(79,70,229,.45);
  }
  .demoRow { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 12px; }
  .demoBtn { border: 1px solid #bfdbfe; background: #eff6ff; color: #1d4ed8; font-size: .74rem; font-weight: 600; padding: 5px 10px; border-radius: 8px; cursor: pointer; }
  /* MAIN PORTAL */
  #portal { display: none; }
  header {
    position: sticky; top: 0; z-index: 40; padding: 12px 22px; background: rgba(255,255,255,.86);
    backdrop-filter: blur(16px); border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
  }
  .brand { display: flex; align-items: center; gap: 10px; }
  .logo { width: 38px; height: 38px; border-radius: 11px; background: linear-gradient(135deg,#2563eb,#7c3aed,#ec4899); color: #fff; font-weight: 900; display: flex; align-items: center; justify-content: center; }
  .container { max-width: 1220px; margin: 0 auto; padding: 20px 16px 40px; display: flex; flex-direction: column; gap: 18px; }
  .hero {
    border-radius: 16px; padding: 20px 22px; color: #fff;
    background: linear-gradient(125deg, #0f172a 0%, #1e3a8a 50%, #4c1d95 100%); background-size: 200% 200%; animation: gradientShift 12s ease infinite;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
  }
  .kpiGrid { display: grid; grid-template-columns: repeat(4,1fr); gap: 12px; }
  @media (max-width: 820px) { .kpiGrid { grid-template-columns: repeat(2,1fr); } }
  .kpi { background: #fff; border: 1px solid #e2e8f0; border-radius: 13px; padding: 14px; }
  .kpi small { font-size: .72rem; font-weight: 700; color: #64748b; text-transform: uppercase; }
  .kpi strong { display: block; font-size: 1.45rem; margin-top: 2px; }
  .modelGrid { display: grid; grid-template-columns: repeat(3,1fr); gap: 10px; }
  @media (max-width: 720px) { .modelGrid { grid-template-columns: 1fr; } }
  .mCard {
    background: #fff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 12px 14px; cursor: pointer;
    transition: all .2s ease; text-align: left;
  }
  .mCard.inactive { opacity: .55; }
  .mCard.active { border-color: #2563eb; background: linear-gradient(135deg,#eff6ff,#fff); opacity: 1; }
  .mCard.active-res { border-color: #10b981; background: linear-gradient(135deg,#ecfdf5,#fff); opacity: 1; }
  .mCard.active-both { border-color: #7c3aed; background: linear-gradient(135deg,#f5f3ff,#fff); opacity: 1; }
  .badge { font-size: .68rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; float: right; }
  .workGrid { display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px; }
  @media (max-width: 860px) { .workGrid { grid-template-columns: 1fr; } }
  .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 16px; position: relative; }
  .drop {
    border: 2px dashed #cbd5e1; border-radius: 12px; min-height: 360px; display: flex; flex-direction: column;
    align-items: center; justify-content: center; cursor: pointer; position: relative; overflow: hidden; background: #f8fafc;
  }
  .drop img { max-width: 100%; max-height: 460px; object-fit: contain; border-radius: 8px; }
  .laser {
    display: none; position: absolute; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg,transparent,#38bdf8,#818cf8,#e879f9,transparent);
    box-shadow: 0 0 18px 4px rgba(56,189,248,.75); animation: scanLaser 2s infinite;
  }
  .statusBox { padding: 14px; border-radius: 12px; font-weight: 800; font-size: 1.05rem; margin-bottom: 12px; }
  .stClean { background: #ecfdf5; border: 1px solid #a7f3d0; color: #065f46; }
  .stDefect { background: #fff1f2; border: 1px solid #fecdd3; color: #9f1239; }
  .stIdle { background: #f8fafc; border: 1px solid #e2e8f0; color: #475569; }
  .barRow { display: flex; align-items: center; gap: 8px; font-size: .8rem; margin: 5px 0; }
  .barTrack { flex: 1; height: 8px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }
  .barFill { height: 100%; border-radius: 999px; }
  table { width: 100%; border-collapse: collapse; font-size: .76rem; margin-top: 8px; }
  th, td { padding: 5px 7px; border-top: 1px solid #e2e8f0; text-align: left; }
  th { background: #f1f5f9; }
</style>
</head>
<body>
<div id="authGate">
  <div class="authCard">
    <h1>TEKSCAN Enterprise QC</h1>
    <p>Masuk Operator Pabrik · Mode Flask + Ngrok (YOLO11m &amp; ResNet50)</p>
    <div class="field"><label>Email Operator</label><input id="lEmail" type="email" value="admin@tekscan.id" /></div>
    <div class="field"><label>Kata Sandi</label><input id="lPass" type="password" value="admin123" /></div>
    <div class="field"><label>Lini Produksi</label>
      <select id="lLine"><option>Lini Tenun A</option><option>Lini Rajut B</option><option>Lini Finishing C</option></select>
    </div>
    <button class="btnGrad" onclick="doLogin()">Masuk ke Dashboard QC →</button>
    <div class="demoRow">
      <button class="demoBtn" onclick="fillDemo('admin@tekscan.id','admin123','Rahman Hanif','Supervisor QC')">Supervisor QC</button>
      <button class="demoBtn" onclick="fillDemo('operator@tekscan.id','operator123','Budi Santoso','Operator Produksi')">Operator</button>
      <button class="demoBtn" onclick="fillDemo('auditor@tekscan.id','auditor123','Siti Rahmawati','QA Auditor')">QA Auditor</button>
    </div>
  </div>
</div>

<div id="portal">
  <header>
    <div class="brand">
      <div class="logo">T</div>
      <div>
        <strong style="font-size:1.05rem;">TEKSCAN Enterprise QC</strong>
        <div style="font-size:.72rem;color:#64748b;" id="srvStatus">Memeriksa Flask Engine…</div>
      </div>
    </div>
    <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
      <span id="opBadge" style="font-size:.78rem;font-weight:600;padding:4px 10px;border-radius:999px;background:#eff6ff;color:#1e40af;border:1px solid #bfdbfe;"></span>
      <button onclick="doLogout()" style="border:1px solid #fecdd3;background:#fff1f2;color:#be123c;padding:5px 12px;border-radius:8px;font-weight:700;cursor:pointer;font-size:.76rem;">Keluar</button>
    </div>
  </header>

  <div class="container">
    <div class="hero">
      <div>
        <h2 style="font-size:1.45rem;margin-bottom:4px;">Stasiun Inspeksi Cacat Kain AI (Flask + Ngrok)</h2>
        <p style="font-size:.84rem;color:#cbd5e1;">Dapat diakses langsung dari HP &amp; laptop lain melalui URL publik Ngrok atau jaringan Wi-Fi lokal.</p>
      </div>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <input id="batchCode" value="BATCH-2026-A01" style="padding:7px 10px;border-radius:8px;border:1px solid rgba(255,255,255,.3);background:rgba(15,23,42,.6);color:#fff;font-weight:700;font-size:.8rem;width:155px;" />
        <button onclick="exportCsv()" style="border:none;background:#10b981;color:#fff;font-weight:700;padding:7px 12px;border-radius:8px;cursor:pointer;font-size:.78rem;">📊 Ekspor CSV</button>
      </div>
    </div>

    <div class="kpiGrid">
      <div class="kpi"><small>Total Inspeksi</small><strong id="kTotal">0 Roll</strong></div>
      <div class="kpi"><small>Pass Rate (Lolos QC)</small><strong id="kPass" style="color:#059669;">100%</strong></div>
      <div class="kpi"><small>Defect Rate (Cacat)</small><strong id="kDefect" style="color:#e11d48;">0%</strong></div>
      <div class="kpi"><small>Latensi Terakhir</small><strong id="kLat">Siap</strong></div>
    </div>

    <div class="modelGrid">
      <button id="btnYolo" class="mCard active" onclick="selectModel('yolo')">
        <span id="bdgYolo" class="badge" style="background:#2563eb;color:#fff;">● Aktif</span>
        <strong>YOLO11m</strong>
        <div style="font-size:.75rem;color:#64748b;margin-top:3px;">Deteksi 6 kelas cacat tekstil (Medium INT8)</div>
      </button>
      <button id="btnResnet" class="mCard inactive" onclick="selectModel('resnet')">
        <span id="bdgResnet" class="badge" style="background:#f1f5f9;color:#94a3b8;">○ Nonaktif</span>
        <strong>ResNet50</strong>
        <div style="font-size:.75rem;color:#64748b;margin-top:3px;">Klasifikasi 7 kelas (6 cacat + bebas cacat)</div>
      </button>
      <button id="btnBoth" class="mCard inactive" onclick="selectModel('both')">
        <span id="bdgBoth" class="badge" style="background:#f1f5f9;color:#94a3b8;">○ Nonaktif</span>
        <strong>Keduanya</strong>
        <div style="font-size:.75rem;color:#64748b;margin-top:3px;">Komparasi YOLO11m vs ResNet50</div>
      </button>
    </div>

    <div class="workGrid">
      <div class="card">
        <label class="drop" for="fileInp">
          <input id="fileInp" type="file" accept="image/*" style="display:none;" onchange="handleUpload(this.files[0])" />
          <div id="laser" class="laser"></div>
          <img id="previewImg" style="display:none;" alt="Pratinjau kain" />
          <div id="dropText" style="text-align:center;color:#64748b;padding:24px;">
            <strong style="display:block;font-size:1rem;color:#0f172a;margin-bottom:4px;">Klik atau Pilih Gambar Kain / Ambil Foto HP</strong>
            <span style="font-size:.82rem;">JPG, PNG, WEBP · Maks 8 MB</span>
          </div>
        </label>
        <div id="imgTools" style="display:none;margin-top:10px;gap:8px;flex-wrap:wrap;">
          <button onclick="toggleOrig(false)" class="demoBtn">Hasil Deteksi</button>
          <button onclick="toggleOrig(true)" class="demoBtn">Gambar Asli</button>
          <button onclick="downloadRes()" class="demoBtn" style="background:#ecfdf5;color:#047857;border-color:#a7f3d0;">⬇ Unduh Hasil</button>
        </div>
      </div>

      <div class="card">
        <div id="statusBox" class="statusBox stIdle">STATUS: Belum ada hasil</div>
        <div id="qcBox" style="display:none;padding:10px 12px;border-radius:10px;margin-bottom:12px;font-size:.8rem;background:#f8fafc;border:1px solid #cbd5e1;"></div>
        <div id="detArea"></div>
        <div id="clsArea" style="margin-top:12px;"></div>
        <div id="compArea" style="margin-top:12px;"></div>
      </div>
    </div>
  </div>
</div>

<script>
let currentModel = "yolo", lastFile = null, origUrl = null, lastRes = null, logs = [];
let curUser = { name: "Rahman Hanif", role: "Supervisor QC", line: "Lini Tenun A" };
const COLORS = { stain:"#dc2626", hole:"#f59e0b", tear:"#10b981", line:"#9333ea", horizontal:"#2563eb", vertical:"#ec4899", defect_free:"#059669" };
const LABELS = { defect_free:"Bebas Cacat", stain:"Noda", hole:"Lubang", tear:"Sobek", line:"Garis", horizontal:"Garis Horizontal", vertical:"Garis Vertikal" };

function fillDemo(e,p,n,r){ document.getElementById("lEmail").value=e; document.getElementById("lPass").value=p; curUser.name=n; curUser.role=r; }
function doLogin(){
  curUser.line = document.getElementById("lLine").value;
  document.getElementById("authGate").style.display="none";
  document.getElementById("portal").style.display="block";
  document.getElementById("opBadge").textContent = `${curUser.name} · ${curUser.role} · ${curUser.line}`;
  checkHealth();
}
function doLogout(){ document.getElementById("portal").style.display="none"; document.getElementById("authGate").style.display="flex"; }

async function checkHealth(){
  try {
    const r = await fetch("/health"); const j = await r.json();
    document.getElementById("srvStatus").textContent = `Server Aktif (Flask + Ngrok) · YOLO11m & ResNet50 (${j.load_time_ms} ms)`;
  } catch { document.getElementById("srvStatus").textContent = "Server tidak terjangkau"; }
}

function selectModel(m){
  currentModel = m;
  const by=document.getElementById("btnYolo"), br=document.getElementById("btnResnet"), bb=document.getElementById("btnBoth");
  const gy=document.getElementById("bdgYolo"), gr=document.getElementById("bdgResnet"), gb=document.getElementById("bdgBoth");
  [by,br,bb].forEach(el => { el.className="mCard inactive"; });
  [gy,gr,gb].forEach(el => { el.textContent="○ Nonaktif"; el.style.background="#f1f5f9"; el.style.color="#94a3b8"; });
  if(m==="yolo"){ by.className="mCard active"; gy.textContent="● Aktif"; gy.style.background="#2563eb"; gy.style.color="#fff"; }
  else if(m==="resnet"){ br.className="mCard active-res"; gr.textContent="● Aktif"; gr.style.background="#059669"; gr.style.color="#fff"; }
  else {
    bb.className="mCard active-both"; gb.textContent="● Komparasi Aktif"; gb.style.background="#7c3aed"; gb.style.color="#fff";
    by.className="mCard"; by.style.opacity="1"; gy.textContent="● Aktif (Komparasi)"; gy.style.background="#e0e7ff"; gy.style.color="#3730a3";
    br.className="mCard"; br.style.opacity="1"; gr.textContent="● Aktif (Komparasi)"; gr.style.background="#d1fae5"; gr.style.color="#065f46";
  }
  if(lastFile) handleUpload(lastFile);
}

async function handleUpload(file){
  if(!file) return;
  lastFile = file;
  if(origUrl) URL.revokeObjectURL(origUrl);
  origUrl = URL.createObjectURL(file);
  const imgEl = document.getElementById("previewImg");
  imgEl.src = origUrl; imgEl.style.display="block";
  document.getElementById("dropText").style.display="none";
  document.getElementById("laser").style.display="block";
  document.getElementById("statusBox").className="statusBox stIdle";
  document.getElementById("statusBox").textContent="Menganalisis serat kain dengan AI…";

  const fd = new FormData(); fd.append("file", file);
  try {
    const res = await fetch(`/predict?model=${currentModel}`, { method:"POST", body:fd });
    const data = await res.json();
    if(!res.ok) throw new Error(data.error || "Error server");
    lastRes = data;
    if(data.annotated_image_base64) imgEl.src = `data:image/jpeg;base64,${data.annotated_image_base64}`;
    document.getElementById("imgTools").style.display="flex";
    renderResult(data, file.name);
  } catch(err) {
    document.getElementById("statusBox").className="statusBox stDefect";
    document.getElementById("statusBox").textContent="Gagal: " + err.message;
  } finally {
    document.getElementById("laser").style.display="none";
  }
}

function toggleOrig(showOrig){
  const imgEl = document.getElementById("previewImg");
  if(showOrig && origUrl) imgEl.src = origUrl;
  else if(lastRes?.annotated_image_base64) imgEl.src = `data:image/jpeg;base64,${lastRes.annotated_image_base64}`;
}
function downloadRes(){
  if(!lastRes?.annotated_image_base64) return;
  const a=document.createElement("a"); a.href=`data:image/jpeg;base64,${lastRes.annotated_image_base64}`;
  a.download="tekscan_hasil_yolo11m.jpg"; a.click();
}

function renderResult(d, fname){
  const sb = document.getElementById("statusBox");
  sb.className = "statusBox " + (d.status==="TIDAK ADA CACAT" ? "stClean" : "stDefect");
  sb.textContent = `STATUS: ${d.status} (${d.latency_ms.toFixed(0)} ms)`;
  if(d.qc_metrics){
    const q=d.qc_metrics;
    const qb=document.getElementById("qcBox"); qb.style.display="block";
    qb.innerHTML = `<strong>Analitik QC:</strong> ${q.grade} · <b>${q.severity}</b> (${q.defect_area_pct}% area)<br/>${q.recommendation}`;
  }
  const detArea = document.getElementById("detArea");
  if(d.model !== "resnet"){
    detArea.innerHTML = `<h4 style="font-size:.86rem;margin-bottom:6px;">Deteksi YOLO11m (${d.detections.length} Kotak · 6 Kelas)</h4>` +
      (d.detections.length ? d.detections.map(x=>`<div class="barRow"><span style="width:130px;font-weight:600;">${x.label_id||x.class}</span><div class="barTrack"><div class="barFill" style="width:${(x.score*100).toFixed(1)}%;background:${COLORS[x.class]||'#2563eb'};"></div></div><span style="width:45px;text-align:right;">${(x.score*100).toFixed(1)}%</span></div>`).join("") : `<p style="font-size:.8rem;color:#64748b;">Tidak ada cacat terdeteksi.</p>`);
  } else detArea.innerHTML = "";

  const clsArea = document.getElementById("clsArea");
  if(d.classification){
    const entries = Object.entries(d.classification.probs).sort((a,b)=>b[1]-a[1]);
    clsArea.innerHTML = `<h4 style="font-size:.86rem;margin-bottom:6px;">Klasifikasi ResNet50 (7 Kelas)</h4>` +
      entries.map(([k,p])=>`<div class="barRow"><span style="width:130px;">${LABELS[k]||k}</span><div class="barTrack"><div class="barFill" style="width:${(p*100).toFixed(1)}%;background:${COLORS[k]||'#2563eb'};"></div></div><span style="width:45px;text-align:right;">${(p*100).toFixed(1)}%</span></div>`).join("");
  } else clsArea.innerHTML = "";

  const compArea = document.getElementById("compArea");
  if(d.comparison){
    compArea.innerHTML = `<h4 style="font-size:.86rem;">Komparasi YOLO11m vs ResNet50</h4><p style="font-size:.78rem;color:#334155;margin:4px 0;">${d.comparison.summary_id}</p>` +
      `<table><thead><tr><th>Kelas</th><th>YOLO11m</th><th>ResNet50</th></tr></thead><tbody>` +
      d.comparison.per_class.map(r=>`<tr><td>${r.label_id}</td><td>${r.yolo_supported ? (r.yolo_count>0 ? `${r.yolo_count} (${(r.yolo_max_score*100).toFixed(0)}%)` : "0") : "—"}</td><td>${(r.resnet_prob*100).toFixed(1)}%</td></tr>`).join("") +
      `</tbody></table>`;
  } else compArea.innerHTML = "";

  logs.unshift({ time:new Date().toLocaleString("id-ID"), op:curUser.name, line:curUser.line, batch:document.getElementById("batchCode").value, fname, status:d.status, grade:d.qc_metrics?.grade||"-", lat:Math.round(d.latency_ms) });
  const tot = logs.length, pass = logs.filter(x=>x.status==="TIDAK ADA CACAT").length;
  document.getElementById("kTotal").textContent = `${tot} Roll`;
  document.getElementById("kPass").textContent = `${Math.round(pass/tot*100)}%`;
  document.getElementById("kDefect").textContent = `${Math.round((tot-pass)/tot*100)}%`;
  document.getElementById("kLat").textContent = `${Math.round(d.latency_ms)} ms`;
}

function exportCsv(){
  if(!logs.length) return alert("Belum ada data pemindaian di sesi ini.");
  const rows = ["Waktu,Operator,Lini,Batch,Berkas,Status,Grade,Latensi_ms", ...logs.map(l=>`"${l.time}","${l.op}","${l.line}","${l.batch}","${l.fname}","${l.status}","${l.grade}",${l.lat}`)];
  const blob = new Blob(["\uFEFF"+rows.join("\n")], {type:"text/csv;charset=utf-8;"});
  const a=document.createElement("a"); a.href=URL.createObjectURL(blob); a.download=`TEKSCAN_Flask_QC_${document.getElementById("batchCode").value}.csv`; a.click();
}
</script>
</body>
</html>
"""


@app.get("/")
def index() -> Response:
    return Response(HTML_PAGE, mimetype="text/html; charset=utf-8")


def main() -> None:
    global _NGROK_URL
    parser = argparse.ArgumentParser(description="Jalankan TEKSCAN Flask + Ngrok Tunnel")
    parser.add_argument("--port", type=int, default=int(os.environ.get("FLASK_PORT", "5000")))
    parser.add_argument("--token", type=str, default=os.environ.get("NGROK_AUTHTOKEN", ""))
    parser.add_argument("--no-ngrok", action="store_true", help="Jalankan Flask saja tanpa Ngrok")
    args = parser.parse_args()

    os.environ["FLASK_PORT"] = str(args.port)
    print(f"[TEKSCAN Flask] Memuat model YOLO11m & ResNet50...")
    eng = _get_engine()
    print(f"[TEKSCAN Flask] Model siap dalam {eng.load_time_ms:.1f} ms!")

    lan_ip = _detect_lan_ip()
    print(f"[TEKSCAN Flask] Lokal   : http://127.0.0.1:{args.port}")
    print(f"[TEKSCAN Flask] LAN WiFi: http://{lan_ip}:{args.port}")

    if not args.no_ngrok:
        try:
            from pyngrok import ngrok  # type: ignore

            if args.token.strip():
                ngrok.set_auth_token(args.token.strip())
            # Tutup tunnel lama jika ada agar tidak melebihi batas free tier (1 tunnel)
            for t in ngrok.get_tunnels():
                ngrok.disconnect(t.public_url)
            tunnel = ngrok.connect(args.port, "http")
            _NGROK_URL = tunnel.public_url
            print(f"[TEKSCAN Ngrok] PUBLIC HTTPS URL: {_NGROK_URL}")
        except Exception as exc:
            print(f"[TEKSCAN Ngrok] Ngrok tidak dapat dijalankan ({exc}).")
            print("[TEKSCAN Tunnel] Mencoba fallback tunnel publik HTTPS via OpenSSH (localhost.run)...")
            try:
                import re
                import subprocess
                import threading

                def _run_ssh_tunnel() -> None:
                    global _NGROK_URL
                    proc = subprocess.Popen(
                        [
                            "ssh",
                            "-o",
                            "StrictHostKeyChecking=no",
                            "-o",
                            "ServerAliveInterval=30",
                            "-R",
                            f"80:127.0.0.1:{args.port}",
                            "nokey@localhost.run",
                        ],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                    if proc.stdout:
                        for line in proc.stdout:
                            m = re.search(r"https://[a-zA-Z0-9.-]+\.lhr\.life", line)
                            if m and not _NGROK_URL:
                                _NGROK_URL = m.group(0)
                                print(f"[TEKSCAN Public HTTPS] URL INTERNET: {_NGROK_URL}", flush=True)

                threading.Thread(target=_run_ssh_tunnel, daemon=True).start()
            except Exception as ssh_exc:
                print(f"[TEKSCAN Tunnel] Fallback SSH juga gagal: {ssh_exc}")

    app.run(host="0.0.0.0", port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
