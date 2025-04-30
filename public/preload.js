const { contextBridge, ipcRenderer } = require('electron');

// Expose protected methods that allow the renderer process to use
// the ipcRenderer without exposing the entire ipcRenderer object
contextBridge.exposeInMainWorld('electron', {
  getDesktopSources: () => ipcRenderer.invoke('getDesktopSources'),
  convertToGif: (videoPath) => ipcRenderer.invoke('convertToGif', videoPath),
  saveFlashcardDeck: (deckData) => ipcRenderer.invoke('saveFlashcardDeck', deckData),
  loadFlashcardDeck: () => ipcRenderer.invoke('loadFlashcardDeck'),
  saveRecording: (buffer) => ipcRenderer.invoke('saveRecording', buffer),
  getStoredFlashcards: () => ipcRenderer.invoke('getStoredFlashcards'),
  updateStoredFlashcards: (flashcards) => ipcRenderer.invoke('updateStoredFlashcards', flashcards)
});
