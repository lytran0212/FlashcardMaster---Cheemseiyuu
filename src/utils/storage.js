/**
 * Utility functions for handling local storage operations
 * Note: Most storage operations are handled through Electron's IPC
 */

/**
 * Get the storage key for flashcards
 * @param {string} deckName - Optional deck name
 * @returns {string} Storage key
 */
export const getFlashcardsKey = (deckName = 'default') => {
  return `flashcards_${deckName}`;
};

/**
 * Serializes a flashcard object for storage
 * @param {Object} flashcard - Flashcard object
 * @returns {Object} Serialized flashcard
 */
export const serializeFlashcard = (flashcard) => {
  // Deep clone to avoid reference issues
  const serialized = JSON.parse(JSON.stringify(flashcard));
  
  // Handle any special serialization needs
  return serialized;
};

/**
 * Deserializes a flashcard object from storage
 * @param {Object} storedFlashcard - Serialized flashcard
 * @returns {Object} Deserialized flashcard
 */
export const deserializeFlashcard = (storedFlashcard) => {
  // Handle any special deserialization needs
  return storedFlashcard;
};

/**
 * Formats a date for display
 * @returns {string} Formatted date string
 */
export const getFormattedDate = () => {
  const now = new Date();
  return now.toISOString().split('T')[0];
};

/**
 * Generates a default filename for saving a deck
 * @returns {string} Default filename
 */
export const getDefaultFilename = () => {
  return `flashcards_${getFormattedDate()}.json`;
};

/**
 * Validates a flashcard deck file
 * @param {Object} data - Data from the file
 * @returns {boolean} True if the data is valid
 */
export const isValidDeckFile = (data) => {
  if (!Array.isArray(data)) {
    return false;
  }
  
  // Check if all items have required structure
  return data.every(card => 
    typeof card === 'object' && 
    card !== null && 
    typeof card.originalText === 'string'
  );
};
