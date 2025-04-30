const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const fs = require('fs');
const { exec } = require('child_process');
const { desktopCapturer } = require('electron');
const Store = require('electron-store');
const ffmpeg = require('fluent-ffmpeg');
const os = require('os');

// Initialize the store for persistent data
const store = new Store();

let mainWindow;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    }
  });

  // Load the index.html from the React app
  const startUrl = process.env.ELECTRON_START_URL || 
    `file://${path.join(__dirname, '../build/index.html')}`;
    
  mainWindow.loadURL(startUrl);

  // Open DevTools in development
  if (process.env.NODE_ENV === 'development') {
    mainWindow.webContents.openDevTools();
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

app.whenReady().then(createWindow);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', () => {
  if (mainWindow === null) {
    createWindow();
  }
});

// Handle getSources request from renderer process
ipcMain.handle('getDesktopSources', async () => {
  try {
    const sources = await desktopCapturer.getSources({ 
      types: ['window', 'screen'],
      thumbnailSize: { width: 400, height: 400 }
    });
    return sources.map(source => ({
      id: source.id,
      name: source.name,
      thumbnail: source.thumbnail.toDataURL()
    }));
  } catch (error) {
    console.error('Error getting desktop sources:', error);
    return [];
  }
});

// Handle temporary file paths for recording
const getTempFilePath = (extension) => {
  const tempDir = path.join(os.tmpdir(), 'flashcard-app');
  if (!fs.existsSync(tempDir)) {
    fs.mkdirSync(tempDir, { recursive: true });
  }
  return path.join(tempDir, `recording-${Date.now()}.${extension}`);
};

// Handle converting video to GIF
ipcMain.handle('convertToGif', async (event, videoPath) => {
  const gifPath = getTempFilePath('gif');
  
  return new Promise((resolve, reject) => {
    ffmpeg(videoPath)
      .outputOptions([
        '-vf', 'fps=10,scale=320:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse',
        '-loop', '0'
      ])
      .save(gifPath)
      .on('end', () => {
        resolve(gifPath);
      })
      .on('error', (err) => {
        console.error('Error during conversion:', err);
        reject(err.message);
      });
  });
});

// Save flashcard deck
ipcMain.handle('saveFlashcardDeck', async (event, deckData) => {
  try {
    const { filePath } = await dialog.showSaveDialog({
      title: 'Save Flashcard Deck',
      defaultPath: 'flashcards.json',
      filters: [{ name: 'JSON', extensions: ['json'] }]
    });
    
    if (filePath) {
      fs.writeFileSync(filePath, JSON.stringify(deckData, null, 2));
      return { success: true, filePath };
    }
    return { success: false, message: 'Save canceled' };
  } catch (error) {
    console.error('Error saving deck:', error);
    return { success: false, message: error.message };
  }
});

// Load flashcard deck
ipcMain.handle('loadFlashcardDeck', async () => {
  try {
    const { filePaths } = await dialog.showOpenDialog({
      title: 'Open Flashcard Deck',
      properties: ['openFile'],
      filters: [{ name: 'JSON', extensions: ['json'] }]
    });
    
    if (filePaths && filePaths.length > 0) {
      const data = fs.readFileSync(filePaths[0], 'utf8');
      return { success: true, data: JSON.parse(data) };
    }
    return { success: false, message: 'Open canceled' };
  } catch (error) {
    console.error('Error loading deck:', error);
    return { success: false, message: error.message };
  }
});

// Save video recording
ipcMain.handle('saveRecording', async (event, buffer) => {
  try {
    const tempFilePath = getTempFilePath('webm');
    fs.writeFileSync(tempFilePath, Buffer.from(buffer));
    return { success: true, filePath: tempFilePath };
  } catch (error) {
    console.error('Error saving recording:', error);
    return { success: false, message: error.message };
  }
});

// Get stored flashcards
ipcMain.handle('getStoredFlashcards', () => {
  return store.get('flashcards', []);
});

// Update stored flashcards
ipcMain.handle('updateStoredFlashcards', (event, flashcards) => {
  store.set('flashcards', flashcards);
  return { success: true };
});
