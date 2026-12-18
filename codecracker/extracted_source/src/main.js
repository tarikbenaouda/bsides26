const path = require('node:path');
const { app, BrowserWindow, Menu, screen } = require('electron');

function createWindow() {
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  const photoHeight = Math.min(640, height - 88, Math.floor((width - 24) * 810 / 524));
  const window = new BrowserWindow({
    width: Math.round(photoHeight * 524 / 810),
    height: photoHeight + 32,
    useContentSize: true,
    type: process.platform === 'linux' ? 'dialog' : 'normal',
    resizable: false,
    maximizable: false,
    fullscreenable: false,
    fullscreen: false,
    alwaysOnTop: true,
    center: true,
    title: 'CodeCracker',
    backgroundColor: '#211b14',
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true }
  });
  window.on('maximize', () => window.unmaximize());
  window.on('enter-full-screen', () => window.setFullScreen(false));
  window.loadFile(path.join(__dirname, 'index.html'));
}

app.whenReady().then(() => {
  Menu.setApplicationMenu(null);
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
