import { initializeApp } from 'https://www.gstatic.com/firebasejs/11.6.0/firebase-app.js';
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
  signOut,
  onAuthStateChanged
} from 'https://www.gstatic.com/firebasejs/11.6.0/firebase-auth.js';
import {
  getFirestore,
  doc,
  setDoc,
  deleteDoc,
  getDoc,
  getDocs,
  collection,
  onSnapshot,
  serverTimestamp
} from 'https://www.gstatic.com/firebasejs/11.6.0/firebase-firestore.js';

const FIREBASE_CONFIG = {
  apiKey: 'AIzaSyB7ohTdi42Fg4RNhGrGs-iWqw6q2Ccq-V0',
  authDomain: 'laptops-seo-geo-2027-be3e5.firebaseapp.com',
  projectId: 'laptops-seo-geo-2027-be3e5',
  storageBucket: 'laptops-seo-geo-2027-be3e5.firebasestorage.app',
  messagingSenderId: '249954181875',
  appId: '1:249954181875:web:9b847f2513d6092f618d86'
};

const ADMIN_EMAILS = ['sukedz06@gmail.com', 'sukedz2006@gmail.com'];

const MAP_KEYS = [
  'taskStatus', 'moStatus', 'moGates', 'monthlyDrafts', 'monthlyCustom',
  'monthlyEdits', 'monthlyReviews', 'monthlyHistory', 'mpStatus',
  'faqMap', 'reportOverrides', 'structDecisions', 'liveActionStatus',
  'ccActionStatus', 'cannStatus'
];
const LIST_KEYS = ['tasks', 'prompts', 'keywords', 'news'];

const app = initializeApp(FIREBASE_CONFIG);
const auth = getAuth(app);
const db = getFirestore(app);
const stateRef = doc(db, 'workspace', 'state');

const state = {
  ready: false,
  connected: false,
  user: null,
  isAdmin: false,
  canEdit: false,
  lastUpdatedAt: null,
  lastUpdatedBy: '',
  lastError: '',
  pendingTimer: null,
  saving: false
};

function notifyUI() {
  if (typeof window.__onCloudMetaChanged === 'function') {
    window.__onCloudMetaChanged({ ...state });
  }
}

function sanitizePayload(L) {
  const out = {};
  for (const k of MAP_KEYS) {
    const v = L?.[k];
    if (v && typeof v === 'object' && !Array.isArray(v)) out[k] = v;
  }
  for (const k of LIST_KEYS) {
    const v = L?.[k];
    if (Array.isArray(v)) out[k] = v.slice(0, 200);
  }
  out.updatedAt = serverTimestamp();
  out.updatedBy = String(state.user?.email || '').toLowerCase();
  return out;
}

async function checkEditorRole(user) {
  if (!user || !user.email || !user.emailVerified) {
    state.isAdmin = false;
    state.canEdit = false;
    notifyUI();
    return;
  }
  const email = user.email.toLowerCase();
  if (ADMIN_EMAILS.includes(email)) {
    state.isAdmin = true;
    state.canEdit = true;
    notifyUI();
    return;
  }
  state.isAdmin = false;
  try {
    const snap = await getDoc(doc(db, 'editors', email));
    state.canEdit = snap.exists();
  } catch {
    state.canEdit = false;
  }
  notifyUI();
}

// Subscribe to shared workspace state in real time (public read — works immediately for Sếp & team)
onSnapshot(
  stateRef,
  (snap) => {
    state.ready = true;
    state.connected = true;
    state.lastError = '';
    if (snap.exists()) {
      const data = snap.data() || {};
      const ts = data.updatedAt?.toDate ? data.updatedAt.toDate().toISOString() : null;
      state.lastUpdatedAt = ts;
      state.lastUpdatedBy = data.updatedBy || '';
      const clean = {};
      for (const k of MAP_KEYS) if (data[k] && typeof data[k] === 'object') clean[k] = data[k];
      for (const k of LIST_KEYS) if (Array.isArray(data[k])) clean[k] = data[k];
      if (typeof window.__onCloudStateUpdated === 'function') {
        window.__onCloudStateUpdated(clean, { updatedAt: ts, updatedBy: state.lastUpdatedBy });
      }
    }
    notifyUI();
  },
  (err) => {
    state.ready = true;
    state.connected = false;
    state.lastError = err?.code || err?.message || 'firestore_error';
    notifyUI();
  }
);

onAuthStateChanged(auth, async (user) => {
  state.user = user
    ? { uid: user.uid, email: user.email || '', displayName: user.displayName || '', photoURL: user.photoURL || '', emailVerified: !!user.emailVerified }
    : null;
  await checkEditorRole(state.user);
});

async function signInGoogle() {
  const provider = new GoogleAuthProvider();
  provider.setCustomParameters({ prompt: 'select_account' });
  const res = await signInWithPopup(auth, provider);
  const u = res.user;
  state.user = { uid: u.uid, email: u.email || '', displayName: u.displayName || '', photoURL: u.photoURL || '', emailVerified: !!u.emailVerified };
  await checkEditorRole(state.user);
  return { ...state };
}

async function signOutGoogle() {
  await signOut(auth);
  state.user = null;
  state.isAdmin = false;
  state.canEdit = false;
  notifyUI();
}

async function saveStateNow(L) {
  if (!state.canEdit || !state.user?.email) {
    return { ok: false, reason: state.user ? 'not_editor' : 'signed_out' };
  }
  state.saving = true;
  notifyUI();
  try {
    const payload = sanitizePayload(L);
    await setDoc(stateRef, payload, { merge: true });
    state.lastError = '';
    return { ok: true };
  } catch (err) {
    state.lastError = err?.code || err?.message || 'write_failed';
    return { ok: false, reason: state.lastError };
  } finally {
    state.saving = false;
    notifyUI();
  }
}

function scheduleSave(L, onDone) {
  if (!state.canEdit) {
    if (onDone) onDone({ ok: false, reason: state.user ? 'not_editor' : 'signed_out' });
    return;
  }
  if (state.pendingTimer) clearTimeout(state.pendingTimer);
  state.pendingTimer = setTimeout(async () => {
    state.pendingTimer = null;
    const res = await saveStateNow(L);
    if (onDone) onDone(res);
  }, 260);
}

async function listEditors() {
  if (!state.isAdmin) return [];
  const snap = await getDocs(collection(db, 'editors'));
  const list = [];
  snap.forEach((d) => list.push({ id: d.id, ...(d.data() || {}) }));
  return list.sort((a, b) => String(a.email || a.id).localeCompare(String(b.email || b.id)));
}

async function addEditor(emailRaw, nameRaw) {
  if (!state.isAdmin) throw new Error('Chỉ tài khoản quản trị mới thêm được người chỉnh sửa.');
  const email = String(emailRaw || '').trim().toLowerCase();
  const name = String(nameRaw || '').trim() || email.split('@')[0];
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) throw new Error('Email không hợp lệ.');
  await setDoc(doc(db, 'editors', email), {
    email,
    name: name.slice(0, 80),
    role: 'editor',
    addedBy: String(state.user.email || '').toLowerCase(),
    addedAt: serverTimestamp()
  });
  return { email, name };
}

async function removeEditor(emailRaw) {
  if (!state.isAdmin) throw new Error('Chỉ tài khoản quản trị mới gỡ được người chỉnh sửa.');
  const email = String(emailRaw || '').trim().toLowerCase();
  await deleteDoc(doc(db, 'editors', email));
}

window.CLOUD_STORE = {
  projectId: FIREBASE_CONFIG.projectId,
  adminEmails: [...ADMIN_EMAILS],
  getState: () => ({ ...state }),
  canEdit: () => !!state.canEdit,
  isAdmin: () => !!state.isAdmin,
  signInGoogle,
  signOutGoogle,
  saveStateNow,
  scheduleSave,
  listEditors,
  addEditor,
  removeEditor
};

notifyUI();
