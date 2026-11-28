"use client";

import { useCallback, useEffect, useState } from "react";
import Scanner from "@/components/Scanner";
import { STATUS_CLEAN, STATUS_DEFECT, type PredictResponse } from "@/lib/api";
import {
  appendSessionScanLog,
  clearSessionScanLogs,
  DEMO_ACCOUNTS,
  exportShiftLogsToCsv,
  FACTORY_SHIFTS,
  getActiveSession,
  loadSessionScanLogs,
  loginAccount,
  PRODUCTION_LINES,
  registerAccount,
  saveActiveSession,
  type FactoryUser,
  type SessionScanLog,
  type UserRole,
} from "@/lib/auth";
import styles from "./FactoryPortal.module.css";

export default function FactoryPortal() {
  const [hydrated, setHydrated] = useState(false);
  const [user, setUser] = useState<FactoryUser | null>(null);
  const [authTab, setAuthTab] = useState<"login" | "register">("login");

  // Form states
  const [name, setName] = useState("");
  const [email, setEmail] = useState("admin@tekscan.id");
  const [password, setPassword] = useState("admin123");
  const [role, setRole] = useState<UserRole>("Operator Produksi");
  const [line, setLine] = useState(PRODUCTION_LINES[0]);
  const [shift, setShift] = useState(FACTORY_SHIFTS[0]);
  const [authError, setAuthError] = useState<string | null>(null);

  // Factory session states
  const [batchCode, setBatchCode] = useState("BATCH-2026-A01");
  const [scanLogs, setScanLogs] = useState<SessionScanLog[]>([]);

  useEffect(() => {
    const existing = getActiveSession();
    if (existing) {
      setUser(existing);
      setLine(existing.line);
      setShift(existing.shift);
    }
    setScanLogs(loadSessionScanLogs());
    setHydrated(true);
  }, []);

  const handleLoginSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    const res = loginAccount(email, password, line, shift);
    if (!res.ok) {
      setAuthError(res.error);
      return;
    }
    setUser(res.user);
  };

  const handleRegisterSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    const res = registerAccount({ name, email, password, role, line, shift });
    if (!res.ok) {
      setAuthError(res.error);
      return;
    }
    setUser(res.user);
  };

  const handleLogout = () => {
    saveActiveSession(null);
    setUser(null);
    setAuthError(null);
  };

  const handleScanComplete = useCallback(
    (res: PredictResponse, fileName: string) => {
      if (!user) return;
      const uniqueClasses = Array.from(
        new Set(res.detections.map((d) => d.label_id || d.class)),
      );
      const entry: SessionScanLog = {
        id: `scan-${Date.now()}`,
        timestamp: new Date().toLocaleString("id-ID"),
        operator: user.name,
        role: user.role,
        shift,
        line,
        batchCode,
        fileName,
        model: res.model.toUpperCase(),
        status: res.status,
        grade: res.qc_metrics?.grade ?? (res.status === STATUS_CLEAN ? "Grade A" : "Periksa"),
        severity: res.qc_metrics?.severity ?? "-",
        defectAreaPct: res.qc_metrics?.defect_area_pct ?? 0,
        defectCount: res.detections.length,
        defectClasses: uniqueClasses.length > 0 ? uniqueClasses.join("; ") : "Bebas Cacat",
        latencyMs: Math.round(res.latency_ms),
      };
      setScanLogs(appendSessionScanLog(entry));
    },
    [user, shift, line, batchCode],
  );

  if (!hydrated) {
    return (
      <div className={styles.authShell}>
        <div className={styles.orbOne} />
        <div className={styles.orbTwo} />
      </div>
    );
  }

  // ==================== HALAMAN LOGIN / REGISTER ====================
  if (!user) {
    return (
      <div className={styles.authShell}>
        <div className={styles.orbOne} />
        <div className={styles.orbTwo} />
        <div className={styles.authGrid}>
          <div className={styles.authHero}>
            <span className={styles.authBrandPill}>
              <span className={styles.liveDot} />
              TEKSCAN Enterprise · AI Quality Control Pabrik
            </span>
            <h1 className={styles.authTitle}>
              Inspeksi Cacat Kain Otomatis Skala Pabrik
            </h1>
            <p className={styles.authDesc}>
              Platform kontrol kualitas tekstil berbasis kecerdasan buatan dengan deteksi objek
              <strong> YOLO11m (6 kelas)</strong>, klasifikasi pembanding <strong>ResNet50 (7 kelas)</strong>,
              pelacakan batch shift, serta ekspor laporan QC industri.
            </p>
            <div className={styles.featureList}>
              <div className={styles.featureChip}>
                <strong>YOLO11m + ResNet50</strong>
                <span>6 kelas cacat + 7 kelas klasifikasi</span>
              </div>
              <div className={styles.featureChip}>
                <strong>Grade &amp; Keparahan QC</strong>
                <span>Grade A/B/C/Reject &amp; luas cacat %</span>
              </div>
              <div className={styles.featureChip}>
                <strong>Manajemen Shift &amp; Batch</strong>
                <span>Rekap operator per lini produksi</span>
              </div>
              <div className={styles.featureChip}>
                <strong>Ekspor Laporan CSV &amp; JSON</strong>
                <span>Siap audit mutu &amp; dokumentasi pabrik</span>
              </div>
            </div>
          </div>

          <div className={styles.authCard}>
            <div className={styles.authTabs}>
              <button
                type="button"
                className={authTab === "login" ? styles.authTabActive : styles.authTab}
                onClick={() => {
                  setAuthTab("login");
                  setAuthError(null);
                }}
              >
                Masuk Operator
              </button>
              <button
                type="button"
                className={authTab === "register" ? styles.authTabActive : styles.authTab}
                onClick={() => {
                  setAuthTab("register");
                  setAuthError(null);
                }}
              >
                Daftar Akun Baru
              </button>
            </div>

            {authError && <div className={styles.authErr}>{authError}</div>}

            {authTab === "login" ? (
              <form onSubmit={handleLoginSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
                <div className={styles.formGroup}>
                  <label htmlFor="login-email">Email Operator / Supervisor</label>
                  <input
                    id="login-email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="admin@tekscan.id"
                  />
                </div>
                <div className={styles.formGroup}>
                  <label htmlFor="login-password">Kata Sandi</label>
                  <input
                    id="login-password"
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Masukkan kata sandi"
                  />
                </div>
                <div className={styles.formRow2}>
                  <div className={styles.formGroup}>
                    <label htmlFor="login-line">Lini Produksi</label>
                    <select id="login-line" value={line} onChange={(e) => setLine(e.target.value)}>
                      {PRODUCTION_LINES.map((l) => (
                        <option key={l} value={l}>{l}</option>
                      ))}
                    </select>
                  </div>
                  <div className={styles.formGroup}>
                    <label htmlFor="login-shift">Shift Kerja</label>
                    <select id="login-shift" value={shift} onChange={(e) => setShift(e.target.value)}>
                      {FACTORY_SHIFTS.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <button type="submit" className={styles.submitBtn}>
                  Masuk ke Dashboard QC Pabrik →
                </button>
              </form>
            ) : (
              <form onSubmit={handleRegisterSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.8rem" }}>
                <div className={styles.formGroup}>
                  <label htmlFor="reg-name">Nama Lengkap</label>
                  <input
                    id="reg-name"
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Contoh: Andi Pratama"
                  />
                </div>
                <div className={styles.formRow2}>
                  <div className={styles.formGroup}>
                    <label htmlFor="reg-email">Email Kerja</label>
                    <input
                      id="reg-email"
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="andi@pabrik.id"
                    />
                  </div>
                  <div className={styles.formGroup}>
                    <label htmlFor="reg-role">Jabatan / Role</label>
                    <select id="reg-role" value={role} onChange={(e) => setRole(e.target.value as UserRole)}>
                      <option value="Operator Produksi">Operator Produksi</option>
                      <option value="Supervisor QC">Supervisor QC</option>
                      <option value="QA Auditor">QA Auditor</option>
                    </select>
                  </div>
                </div>
                <div className={styles.formGroup}>
                  <label htmlFor="reg-password">Kata Sandi (min. 6 karakter)</label>
                  <input
                    id="reg-password"
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                  />
                </div>
                <div className={styles.formRow2}>
                  <div className={styles.formGroup}>
                    <label htmlFor="reg-line">Lini Produksi</label>
                    <select id="reg-line" value={line} onChange={(e) => setLine(e.target.value)}>
                      {PRODUCTION_LINES.map((l) => (
                        <option key={l} value={l}>{l}</option>
                      ))}
                    </select>
                  </div>
                  <div className={styles.formGroup}>
                    <label htmlFor="reg-shift">Shift Kerja</label>
                    <select id="reg-shift" value={shift} onChange={(e) => setShift(e.target.value)}>
                      {FACTORY_SHIFTS.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <button type="submit" className={styles.submitBtn}>
                  Buat Akun &amp; Mulai Inspeksi →
                </button>
              </form>
            )}

            <div className={styles.demoAccountsBox}>
              <span className={styles.demoAccountsTitle}>Akses Cepat Akun Demo Pabrik (1-Klik)</span>
              <div className={styles.demoBtnRow}>
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.id}
                    type="button"
                    className={styles.demoQuickBtn}
                    onClick={() => {
                      setAuthTab("login");
                      setEmail(acc.email);
                      setPassword(acc.password);
                      setLine(acc.line);
                      setAuthError(null);
                    }}
                  >
                    {acc.role}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ==================== DASHBOARD QC SKALA PABRIK ====================
  const totalScans = scanLogs.length;
  const passCount = scanLogs.filter((l) => l.status === STATUS_CLEAN).length;
  const defectCount = scanLogs.filter((l) => l.status === STATUS_DEFECT).length;
  const passRate = totalScans > 0 ? Math.round((passCount / totalScans) * 100) : 100;
  const defectRate = totalScans > 0 ? Math.round((defectCount / totalScans) * 100) : 0;
  const avgLatency =
    totalScans > 0
      ? Math.round(scanLogs.reduce((sum, l) => sum + l.latencyMs, 0) / totalScans)
      : 0;

  return (
    <div className={styles.portalPage}>
      <header className={styles.portalHeader}>
        <div className={styles.portalHeaderInner}>
          <div className={styles.brandGroup}>
            <div className={styles.logoOrb} aria-hidden>T</div>
            <div>
              <div className={styles.brandTitle}>TEKSCAN Enterprise QC</div>
              <div className={styles.brandSub}>YOLO11m (6 Kelas) · ResNet50 (7 Kelas)</div>
            </div>
          </div>

          <div className={styles.operatorBar}>
            <span className={styles.shiftBadge}>
              <span className={styles.liveDot} />
              {line} · {shift.split("·")[0].trim()}
            </span>
            <div className={styles.userChip}>
              <div className={styles.avatar}>{user.avatarInitials}</div>
              <div className={styles.userMeta}>
                <strong>{user.name}</strong>
                <span>{user.role}</span>
              </div>
            </div>
            <button type="button" className={styles.logoutBtn} onClick={handleLogout}>
              Keluar
            </button>
          </div>
        </div>
      </header>

      <main className={styles.portalMain}>
        <section className={styles.heroBanner}>
          <div>
            <h1>Stasiun Inspeksi Cacat Kain AI</h1>
            <p>
              Pemindaian optik real-time skala pabrik. Setiap hasil inspeksi dicatat pada batch produksi aktif
              dan siap diekspor sebagai laporan audit mutu (CSV/JSON).
            </p>
          </div>
          <div className={styles.batchControls}>
            <input
              type="text"
              className={styles.batchInput}
              value={batchCode}
              onChange={(e) => setBatchCode(e.target.value)}
              aria-label="Kode Batch Produksi"
              placeholder="BATCH-2026-A01"
            />
            <select
              className={styles.batchSelect}
              value={line}
              onChange={(e) => setLine(e.target.value)}
              aria-label="Pilih Lini Produksi"
            >
              {PRODUCTION_LINES.map((l) => (
                <option key={l} value={l}>{l}</option>
              ))}
            </select>
            <button
              type="button"
              className={styles.exportCsvBtn}
              disabled={scanLogs.length === 0}
              onClick={() => exportShiftLogsToCsv(scanLogs, batchCode)}
            >
              📊 Ekspor Laporan Shift ({scanLogs.length})
            </button>
            {scanLogs.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  clearSessionScanLogs();
                  setScanLogs([]);
                }}
                style={{
                  border: "1px solid rgba(255,255,255,0.28)",
                  background: "transparent",
                  color: "#e2e8f0",
                  fontSize: "0.74rem",
                  padding: "0.42rem 0.65rem",
                  borderRadius: "8px",
                  cursor: "pointer",
                }}
              >
                Reset Sesi
              </button>
            )}
          </div>
        </section>

        <section className={styles.kpiGrid} aria-label="Ringkasan KPI Produksi">
          <div className={styles.kpiCard}>
            <span className={styles.kpiLabel}>Total Inspeksi Sesi</span>
            <span className={styles.kpiValue}>{totalScans} Roll</span>
            <span className={styles.kpiSub}>Batch aktif: <b>{batchCode}</b></span>
          </div>
          <div className={styles.kpiCard}>
            <span className={styles.kpiLabel}>Pass Rate (Lolos QC)</span>
            <span className={styles.kpiValue} style={{ color: "#059669" }}>{passRate}%</span>
            <div className={styles.kpiBarTrack}>
              <div className={styles.kpiBarFillGreen} style={{ width: `${passRate}%` }} />
            </div>
            <span className={styles.kpiSub}>{passCount} kain Grade A bebas cacat</span>
          </div>
          <div className={styles.kpiCard}>
            <span className={styles.kpiLabel}>Defect Rate (Cacat)</span>
            <span className={styles.kpiValue} style={{ color: defectRate > 0 ? "#e11d48" : "#0f172a" }}>{defectRate}%</span>
            <div className={styles.kpiBarTrack}>
              <div className={styles.kpiBarFillRed} style={{ width: `${defectRate}%` }} />
            </div>
            <span className={styles.kpiSub}>{defectCount} kain terdeteksi cacat</span>
          </div>
          <div className={styles.kpiCard}>
            <span className={styles.kpiLabel}>Rata-rata Latensi AI</span>
            <span className={styles.kpiValue}>{avgLatency > 0 ? `${avgLatency} ms` : "Siap"}</span>
            <span className={styles.kpiSub}>Engine: YOLO11m INT8 + ResNet50</span>
          </div>
        </section>

        <Scanner onScanComplete={handleScanComplete} />
      </main>

      <footer className={styles.portalFooter}>
        <p>
          TEKSCAN Enterprise QC &copy; 2026 &middot; Universitas Bina Sarana Informatika &middot;
          Pengolahan Citra &middot; Operator: <strong>{user.name}</strong> ({user.role})
        </p>
      </footer>
    </div>
  );
}
