import React, { useState } from 'react';
import Recorder from './Recorder';

function Flashcard({ card, index, updateFlashcard, deleteFlashcard }) {
  const [isFlipped, setIsFlipped] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [showRecorder, setShowRecorder] = useState(false);
  const [editedCard, setEditedCard] = useState({ ...card });

  const handleFlip = () => {
    if (!isEditing) {
      setIsFlipped(!isFlipped);
    }
  };

  const handleEdit = () => {
    setIsEditing(true);
    setEditedCard({ ...card });
  };

  const handleSave = () => {
    updateFlashcard(editedCard, index);
    setIsEditing(false);
  };

  const handleCancel = () => {
    setIsEditing(false);
    setEditedCard({ ...card });
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setEditedCard({ ...editedCard, [name]: value });
  };

  const handleDelete = () => {
    if (window.confirm('Are you sure you want to delete this flashcard?')) {
      deleteFlashcard(index);
    }
  };

  const handleGifAdded = (gifUrl) => {
    updateFlashcard({ ...card, gifUrl }, index);
    setShowRecorder(false);
  };

  const renderFrontSide = () => (
    <div className="flashcard-front">
      {card.gifUrl && (
        <div className="gif-container mb-3">
          <img src={card.gifUrl} alt="Card Animation" />
        </div>
      )}
      <h3 className="original-text">{card.originalText}</h3>
      <p className="text-muted mt-2">Click to flip</p>
    </div>
  );

  const renderBackSide = () => {
    if (isEditing) {
      return (
        <div className="flashcard-back">
          <form>
            <div className="form-group">
              <label htmlFor="originalText">Original Text:</label>
              <input
                type="text"
                className="form-control"
                id="originalText"
                name="originalText"
                value={editedCard.originalText || ''}
                onChange={handleInputChange}
              />
            </div>
            <div className="form-group">
              <label htmlFor="romaji">Romaji:</label>
              <input
                type="text"
                className="form-control"
                id="romaji"
                name="romaji"
                value={editedCard.romaji || ''}
                onChange={handleInputChange}
              />
            </div>
            <div className="form-group">
              <label htmlFor="meaning">Meaning:</label>
              <input
                type="text"
                className="form-control"
                id="meaning"
                name="meaning"
                value={editedCard.meaning || ''}
                onChange={handleInputChange}
              />
            </div>
            <div className="form-group">
              <label htmlFor="notes">Notes:</label>
              <textarea
                className="form-control"
                id="notes"
                name="notes"
                value={editedCard.notes || ''}
                onChange={handleInputChange}
                rows="3"
              ></textarea>
            </div>
            <div className="d-flex justify-content-between mt-3">
              <button type="button" className="btn btn-secondary" onClick={handleCancel}>
                Cancel
              </button>
              <button type="button" className="btn btn-primary" onClick={handleSave}>
                Save
              </button>
            </div>
          </form>
        </div>
      );
    }

    return (
      <div className="flashcard-back">
        <div className="text-end mb-2">
          <button className="btn btn-sm btn-outline-primary me-2" onClick={handleEdit}>
            <i className="fas fa-edit"></i> Edit
          </button>
          <button className="btn btn-sm btn-outline-danger" onClick={handleDelete}>
            <i className="fas fa-trash-alt"></i> Delete
          </button>
        </div>
        <div className="card-content">
          <div className="mb-3">
            <strong>Original Text:</strong>
            <p>{card.originalText || 'N/A'}</p>
          </div>
          <div className="mb-3">
            <strong>Romaji:</strong>
            <p>{card.romaji || 'N/A'}</p>
          </div>
          <div className="mb-3">
            <strong>Meaning:</strong>
            <p>{card.meaning || 'N/A'}</p>
          </div>
          <div className="mb-3">
            <strong>Notes:</strong>
            <p>{card.notes || 'N/A'}</p>
          </div>
          <button
            className="btn btn-primary mt-2"
            onClick={() => setShowRecorder(!showRecorder)}
          >
            {showRecorder ? 'Hide Recorder' : 'Record Screen and Audio'}
          </button>
          {showRecorder && <Recorder onGifReady={handleGifAdded} />}
        </div>
      </div>
    );
  };

  return (
    <div className={`flashcard mb-4 ${isFlipped ? 'flipped' : ''}`}>
      <div className="card" style={{ minHeight: '400px' }}>
        <div className="flashcard-inner h-100" onClick={handleFlip}>
          {isFlipped ? renderBackSide() : renderFrontSide()}
        </div>
      </div>
    </div>
  );
}

export default Flashcard;
