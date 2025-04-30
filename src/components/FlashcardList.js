import React from 'react';
import Flashcard from './Flashcard';

function FlashcardList({ flashcards, currentIndex, updateFlashcard, deleteFlashcard }) {
  if (flashcards.length === 0) {
    return <div className="alert alert-info">No flashcards available.</div>;
  }

  // Only display the current flashcard
  const currentCard = flashcards[currentIndex];
  
  return (
    <div className="flashcard-list">
      <Flashcard 
        key={`flashcard-${currentIndex}`}
        card={currentCard} 
        index={currentIndex} 
        updateFlashcard={updateFlashcard}
        deleteFlashcard={deleteFlashcard}
      />
    </div>
  );
}

export default FlashcardList;
