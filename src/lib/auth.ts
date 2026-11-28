export type UserRole = "Supervisor QC" | "Operator Produksi" | "QA Auditor";

export interface FactoryUser {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  line: string;
  shift: string;
  avatarInitials: string;
}

interface StoredAccount extends FactoryUser {
  password: string;
}

export interface SessionScanLog {
  id: string;
  timestamp: string;
  operator: string;
  role: UserRole;
  shift: string;
  line: string;
  batchCode: string;
  fileName: string;
  model: string;
  status: string;
  grade: string;
  severity: string;
  defectAreaPct: number;
  defectCount: number;
  defectClasses: string;
  latencyMs: number;
}

const ACCOUNTS_KEY = "tekscan_factory_accounts_v1";
const SESSION_KEY = "tekscan_factory_session_v1";
const SCAN_LOGS_KEY = "tekscan_factory_scan_logs_v1";

export const DEMO_ACCOUNTS: StoredAccount[] = [
  {
    id: "usr-sup-01",
    name: "Rahman Hanif",
    email: "admin@tekscan.id",
    password: "admin123",
    role: "Supervisor QC",
    line: "Lini Tenun A",
    shift: "Shift 1 (Pagi)",
    avatarInitials: "RH",
  },
  {
    id: "usr-opr-02",
    name: "Budi Santoso",
    email: "operator@tekscan.id",
    password: "operator123",
    role: "Operator Produksi",
    line: "Lini Rajut B",
    shift: "Shift 2 (Siang)",
    avatarInitials: "BS",
  },
  {
    id: "usr-aud-03",
    name: "Siti Rahmawati",
    email: "auditor@tekscan.id",
    password: "auditor123",
    role: "QA Auditor",
    line: "Lini Finishing C",
    shift: "Shift 1 (Pagi)",
    avatarInitials: "SR",
  },
];

export const PRODUCTION_LINES = [
  "Lini Tenun A",
  "Lini Rajut B",
  "Lini Finishing C",
  "Lini Inspeksi Ekspor D",
];

export const FACTORY_SHIFTS = [
  "Shift 1 (Pagi · 07:00-15:00)",
  "Shift 2 (Siang · 15:00-23:00)",
  "Shift 3 (Malam · 23:00-07:00)",
];

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "OP";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function loadAccounts(): StoredAccount[] {
  if (typeof window === "undefined") return DEMO_ACCOUNTS;
  try {
    const raw = window.localStorage.getItem(ACCOUNTS_KEY);
    if (!raw) {
      window.localStorage.setItem(ACCOUNTS_KEY, JSON.stringify(DEMO_ACCOUNTS));
      return DEMO_ACCOUNTS;
    }
    const parsed = JSON.parse(raw) as StoredAccount[];
    return Array.isArray(parsed) && parsed.length > 0 ? parsed : DEMO_ACCOUNTS;
  } catch {
    return DEMO_ACCOUNTS;
  }
}

export function getActiveSession(): FactoryUser | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(SESSION_KEY);
    return raw ? (JSON.parse(raw) as FactoryUser) : null;
  } catch {
    return null;
  }
}

export function saveActiveSession(user: FactoryUser | null): void {
  if (typeof window === "undefined") return;
  try {
    if (user) {
      window.localStorage.setItem(SESSION_KEY, JSON.stringify(user));
    } else {
      window.localStorage.removeItem(SESSION_KEY);
    }
  } catch {
    // Abaikan error storage
  }
}

export function loginAccount(
  email: string,
  password: string,
  line?: string,
  shift?: string,
): { ok: true; user: FactoryUser } | { ok: false; error: string } {
  const cleanEmail = email.trim().toLowerCase();
  const accounts = loadAccounts();
  const found = accounts.find((a) => a.email.toLowerCase() === cleanEmail);
  if (!found || found.password !== password) {
    return { ok: false, error: "Email atau kata sandi tidak cocok. Gunakan akun demo atau daftar akun baru." };
  }
  const sessionUser: FactoryUser = {
    id: found.id,
    name: found.name,
    email: found.email,
    role: found.role,
    line: line || found.line,
    shift: shift || found.shift,
    avatarInitials: found.avatarInitials || getInitials(found.name),
  };
  saveActiveSession(sessionUser);
  return { ok: true, user: sessionUser };
}

export function registerAccount(input: {
  name: string;
  email: string;
  password: string;
  role: UserRole;
  line: string;
  shift: string;
}): { ok: true; user: FactoryUser } | { ok: false; error: string } {
  const cleanEmail = input.email.trim().toLowerCase();
  if (!input.name.trim()) return { ok: false, error: "Nama lengkap operator wajib diisi." };
  if (!cleanEmail.includes("@")) return { ok: false, error: "Format email tidak valid." };
  if (input.password.length < 6) return { ok: false, error: "Kata sandi minimal 6 karakter." };

  const accounts = loadAccounts();
  if (accounts.some((a) => a.email.toLowerCase() === cleanEmail)) {
    return { ok: false, error: "Email sudah terdaftar. Silakan masuk menggunakan akun tersebut." };
  }

  const newAcc: StoredAccount = {
    id: `usr-${Date.now()}`,
    name: input.name.trim(),
    email: cleanEmail,
    password: input.password,
    role: input.role,
    line: input.line,
    shift: input.shift,
    avatarInitials: getInitials(input.name),
  };

  try {
    window.localStorage.setItem(ACCOUNTS_KEY, JSON.stringify([...accounts, newAcc]));
  } catch {
    // Abaikan error kuota
  }

  const { password: _pwd, ...sessionUser } = newAcc;
  void _pwd;
  saveActiveSession(sessionUser);
  return { ok: true, user: sessionUser };
}

export function loadSessionScanLogs(): SessionScanLog[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(SCAN_LOGS_KEY);
    return raw ? (JSON.parse(raw) as SessionScanLog[]) : [];
  } catch {
    return [];
  }
}

export function appendSessionScanLog(log: SessionScanLog): SessionScanLog[] {
  const prev = loadSessionScanLogs();
  const next = [log, ...prev].slice(0, 200);
  try {
    window.localStorage.setItem(SCAN_LOGS_KEY, JSON.stringify(next));
  } catch {
    // Abaikan error storage
  }
  return next;
}

export function clearSessionScanLogs(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(SCAN_LOGS_KEY);
  } catch {
    // Abaikan
  }
}

export function exportShiftLogsToCsv(logs: SessionScanLog[], batchCode: string): void {
  const header = [
    "Waktu",
    "Operator",
    "Role",
    "Shift",
    "Lini Produksi",
    "Kode Batch",
    "Nama Berkas",
    "Model AI",
    "Status QC",
    "Grade",
    "Keparahan",
    "Luas Cacat (%)",
    "Jumlah Cacat",
    "Jenis Cacat",
    "Latensi (ms)",
  ];
  const esc = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const rows = logs.map((l) =>
    [
      l.timestamp,
      l.operator,
      l.role,
      l.shift,
      l.line,
      l.batchCode,
      l.fileName,
      l.model,
      l.status,
      l.grade,
      l.severity,
      l.defectAreaPct,
      l.defectCount,
      l.defectClasses,
      l.latencyMs,
    ]
      .map(esc)
      .join(","),
  );
  const csv = "\uFEFF" + [header.join(","), ...rows].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `TEKSCAN_Laporan_QC_${batchCode.replace(/[^a-zA-Z0-9-_]/g, "_")}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}
