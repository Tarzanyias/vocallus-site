// firebase-messaging-sw.js - shows Vocallus call alerts on the device.
// Always shows the alert, even when a Vocallus tab is open.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));

self.addEventListener('push', (e) => {
  let p = {};
  try { p = e.data ? e.data.json() : {}; } catch (err) {}
  const n = p.notification || {}, d = p.data || {};
  const link = (p.fcmOptions && p.fcmOptions.link) || n.click_action || d.link || '/Pages/history.html';
  e.waitUntil(self.registration.showNotification(n.title || d.title || 'Vocallus', {
    body: n.body || d.body || '',
    icon: n.icon || '/Images/icon-192.png',
    tag: p.fcmMessageId || String(Date.now()),
    data: { link }
  }));
});

self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  const url = new URL((e.notification.data && e.notification.data.link) || '/Pages/history.html', self.location.origin).href;
  e.waitUntil((async () => {
    const tabs = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    const tab = tabs.find(t => new URL(t.url).origin === self.location.origin);
    if (tab) {
      try { await tab.focus(); await tab.navigate(url); return; } catch (err) {}
    }
    await self.clients.openWindow(url);
  })());
});
