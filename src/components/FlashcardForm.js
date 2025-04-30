import React, { useState } from 'react';

function FlashcardForm({ addFlashcard }) {
  const [formData, setFormData] = useState({
    originalText: '',
    romaji: '',
    meaning: '',
    notes: '',
    gifUrl: null
  });

  const [error, setError] = useState('');

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData({ ...formData, [name]: value });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    
    // Validate the form
    if (!formData.originalText) {
      setError('Original text is required');
      return;
    }
    
    // Add the new flashcard
    addFlashcard(formData);
    
    // Reset the form
    setFormData({
      originalText: '',
      romaji: '',
      meaning: '',
      notes: '',
      gifUrl: null
    });
    
    setError('');
  };

  return (
    <div className="card mb-4">
      <div className="card-header">
        <h4>Create New Flashcard</h4>
      </div>
      <div className="card-body">
        <form onSubmit={handleSubmit}>
          {error && <div className="alert alert-danger">{error}</div>}
          
          <div className="form-group mb-3">
            <label htmlFor="originalText">Original Text (Front of Card) *</label>
            <input
              type="text"
              className="form-control"
              id="originalText"
              name="originalText"
              value={formData.originalText}
              onChange={handleInputChange}
              placeholder="Enter the original text"
            />
          </div>
          
          <div className="form-group mb-3">
            <label htmlFor="romaji">Romaji</label>
            <input
              type="text"
              className="form-control"
              id="romaji"
              name="romaji"
              value={formData.romaji}
              onChange={handleInputChange}
              placeholder="Enter romaji"
            />
          </div>
          
          <div className="form-group mb-3">
            <label htmlFor="meaning">Meaning</label>
            <input
              type="text"
              className="form-control"
              id="meaning"
              name="meaning"
              value={formData.meaning}
              onChange={handleInputChange}
              placeholder="Enter the meaning"
            />
          </div>
          
          <div className="form-group mb-3">
            <label htmlFor="notes">Notes</label>
            <textarea
              className="form-control"
              id="notes"
              name="notes"
              rows="3"
              value={formData.notes}
              onChange={handleInputChange}
              placeholder="Add any notes or additional information"
            ></textarea>
          </div>
          
          <button type="submit" className="btn btn-success w-100">
            <i className="fas fa-plus-circle"></i> Add Flashcard
          </button>
        </form>
      </div>
    </div>
  );
}

export default FlashcardForm;
