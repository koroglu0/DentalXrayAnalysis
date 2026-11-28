import { useEffect, useState } from 'react';

// Oturum localStorage'da tutulduğu için tüm sekmeler ortak. Başka bir sekmede
// çıkış yapılırsa ya da farklı bir kullanıcı giriş yaparsa bu sekme eski
// kullanıcıyı göstermeye devam etmesin diye sayfayı yeniden yüklüyoruz.
// 'storage' olayı yalnızca değişikliği yapmayan sekmelerde tetiklenir.

const NOTICE_KEY = 'sessionChangedNotice';

const parseUser = (value) => {
  if (!value) return null;
  try {
    return JSON.parse(value);
  } catch {
    return null;
  }
};

const userId = (user) => user?.email || user?.id || null;

const homeFor = (role) => {
  if (role === 'admin') return '/admin';
  if (role === 'doctor') return '/doctor';
  if (role === 'patient') return '/patient/upload';
  return '/';
};

const redirect = (path, notice) => {
  // Giriş akışının ortasındaki sekmeyi bölme
  if (window.location.pathname.startsWith('/auth/callback')) return;
  sessionStorage.setItem(NOTICE_KEY, notice);
  window.location.replace(path);
};

export default function SessionSync() {
  const [notice, setNotice] = useState(() => sessionStorage.getItem(NOTICE_KEY));

  useEffect(() => {
    if (notice) sessionStorage.removeItem(NOTICE_KEY);
  }, [notice]);

  useEffect(() => {
    const onStorage = (e) => {
      if (e.storageArea !== localStorage) return;

      // localStorage.clear() ya da token silindi → çıkış yapıldı
      if (e.key === null || (e.key === 'token' && !e.newValue)) {
        redirect('/login', 'Başka bir sekmede oturum kapatıldı.');
        return;
      }

      if (e.key !== 'user') return;

      const oldUser = parseUser(e.oldValue);
      const newUser = parseUser(e.newValue);

      if (!newUser) {
        redirect('/login', 'Başka bir sekmede oturum kapatıldı.');
      } else if (userId(oldUser) !== userId(newUser)) {
        redirect(homeFor(newUser.role), `Başka bir sekmede ${newUser.email || 'farklı bir kullanıcı'} olarak giriş yapıldı.`);
      } else if (oldUser?.role !== newUser.role) {
        redirect(homeFor(newUser.role), 'Hesap rolünüz başka bir sekmede güncellendi.');
      }
    };

    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  if (!notice) return null;

  return (
    <div className="fixed top-4 left-1/2 -translate-x-1/2 z-[1000] flex items-center gap-3 rounded-lg bg-gray-900 text-white dark:bg-white dark:text-gray-900 px-4 py-3 shadow-lg text-sm max-w-[90vw]">
      <span>{notice}</span>
      <button
        type="button"
        onClick={() => setNotice(null)}
        className="opacity-70 hover:opacity-100"
        aria-label="Kapat"
      >
        ✕
      </button>
    </div>
  );
}
