// This file is only needed if we do client-side GIF conversion
// In our implementation, we're using the Electron main process with ffmpeg for conversion
// This file can serve as a placeholder for any client-side helpers we might need

/**
 * Helper for processing GIF-related operations
 * Currently most GIF functions are handled in the main process
 */
export const displayGif = (gifUrl) => {
  if (!gifUrl) return null;
  
  // Create an image element for the GIF
  const img = document.createElement('img');
  img.src = gifUrl;
  img.alt = 'Recording GIF';
  img.style.maxWidth = '100%';
  img.style.height = 'auto';
  
  return img;
};

/**
 * Format file size for display
 * @param {number} bytes - File size in bytes
 * @returns {string} Formatted file size
 */
export const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes';
  
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  
  return `${parseFloat((bytes / Math.pow(1024, i)).toFixed(2))} ${sizes[i]}`;
};

/**
 * Check if a file is a GIF
 * @param {string} filePath - Path to the file
 * @returns {boolean} True if the file is a GIF
 */
export const isGif = (filePath) => {
  return filePath && filePath.toLowerCase().endsWith('.gif');
};
