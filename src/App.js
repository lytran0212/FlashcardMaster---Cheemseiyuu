import React, { useState, useEffect } from 'react';
import FlashcardList from './components/FlashcardList';
import FlashcardForm from './components/FlashcardForm';
import 'bootstrap/dist/css/bootstrap.min.css';

function App() {
  const [flashcards, setFlashcards] = useState([]);
  const [currentCardIndex, setCurrentCardIndex] = useState(0);
  const [isDeckModified, setIsDeckModified] = useState(false);

  // Load flashcards from storage on component mount
  useEffect(() => {
    loadFlashcardsFromStorage();
  }, []);

  // Save flashcards to storage when they change
  useEffect(() => {
    if (flashcards.length > 0) {
      saveFlashcardsToStorage();
      setIsDeckModified(true);
    }
  }, [flashcards]);

  const loadFlashcardsFromStorage = async () => {
    try {
      const storedFlashcards = await window.electron.getStoredFlashcards();
      if (storedFlashcards && storedFlashcards.length > 0) {
        setFlashcards(storedFlashcards);
      }
    } catch (error) {
      console.error('Failed to load flashcards from storage:', error);
    }
  };

  const saveFlashcardsToStorage = async () => {
    try {
      await window.electron.updateStoredFlashcards(flashcards);
    } catch (error) {
      console.error('Failed to save flashcards to storage:', error);
    }
  };

  const addFlashcard = (newCard) => {
    setFlashcards([...flashcards, newCard]);
  };

  const updateFlashcard = (updatedCard, index) => {
    const newFlashcards = [...flashcards];
    newFlashcards[index] = updatedCard;
    setFlashcards(newFlashcards);
  };

  const deleteFlashcard = (index) => {
    const newFlashcards = flashcards.filter((_, i) => i !== index);
    setFlashcards(newFlashcards);
    if (currentCardIndex >= index && currentCardIndex > 0) {
      setCurrentCardIndex(currentCardIndex - 1);
    }
  };

  const handleNext = () => {
    if (currentCardIndex < flashcards.length - 1) {
      setCurrentCardIndex(currentCardIndex + 1);
    }
  };

  const handlePrevious = () => {
    if (currentCardIndex > 0) {
      setCurrentCardIndex(currentCardIndex - 1);
    }
  };

  const handleSaveDeck = async () => {
    try {
      const result = await window.electron.saveFlashcardDeck(flashcards);
      if (result.success) {
        alert(`Deck saved successfully to ${result.filePath}`);
        setIsDeckModified(false);
      } else {
        alert(`Failed to save deck: ${result.message}`);
      }
    } catch (error) {
      console.error('Error saving deck:', error);
      alert(`Error saving deck: ${error.message}`);
    }
  };

  const handleLoadDeck = async () => {
    try {
      const result = await window.electron.loadFlashcardDeck();
      if (result.success) {
        setFlashcards(result.data);
        setCurrentCardIndex(0);
        setIsDeckModified(false);
        alert('Deck loaded successfully!');
      } else if (result.message) {
        alert(`Failed to load deck: ${result.message}`);
      }
    } catch (error) {
      console.error('Error loading deck:', error);
      alert(`Error loading deck: ${error.message}`);
    }
  };

  const handleNewDeck = () => {
    if (isDeckModified) {
      const confirmNew = window.confirm('You have unsaved changes. Are you sure you want to create a new deck?');
      if (!confirmNew) return;
    }
    setFlashcards([]);
    setCurrentCardIndex(0);
    setIsDeckModified(false);
  };

  return (
    <div className="container py-4">
      <div className="row">
        <div className="col-12">
          <h1 className="mb-4 text-center">Language Learning Flashcards</h1>
          <div className="d-flex justify-content-center mb-4">
            <div className="btn-group" role="group">
              <button 
                className="btn btn-outline-primary" 
                onClick={handleNewDeck}
              >
                <i className="fas fa-file"></i> New Deck
              </button>
              <button 
                className="btn btn-outline-success" 
                onClick={handleSaveDeck}
                disabled={flashcards.length === 0}
              >
                <i className="fas fa-save"></i> Save Deck
              </button>
              <button 
                className="btn btn-outline-info" 
                onClick={handleLoadDeck}
              >
                <i className="fas fa-folder-open"></i> Load Deck
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="row">
        <div className="col-lg-6">
          <FlashcardForm addFlashcard={addFlashcard} />
        </div>
        <div className="col-lg-6">
          {flashcards.length > 0 ? (
            <div>
              <FlashcardList 
                flashcards={flashcards} 
                currentIndex={currentCardIndex}
                updateFlashcard={updateFlashcard}
                deleteFlashcard={deleteFlashcard}
              />
              
              <div className="d-flex justify-content-between mt-3">
                <button 
                  className="btn btn-primary" 
                  onClick={handlePrevious}
                  disabled={currentCardIndex === 0}
                >
                  <i className="fas fa-chevron-left"></i> Previous
                </button>
                <span className="align-self-center">
                  {currentCardIndex + 1} of {flashcards.length}
                </span>
                <button 
                  className="btn btn-primary" 
                  onClick={handleNext}
                  disabled={currentCardIndex === flashcards.length - 1}
                >
                  Next <i className="fas fa-chevron-right"></i>
                </button>
              </div>
            </div>
          ) : (
            <div className="alert alert-info">
              No flashcards yet. Create a new flashcard or load a deck to get started.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
