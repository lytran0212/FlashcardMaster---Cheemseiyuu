import React, { useState, useRef } from 'react';

function Recorder({ onGifReady }) {
  const [isRecording, setIsRecording] = useState(false);
  const [isPreparing, setIsPreparing] = useState(false);
  const [selectedSource, setSelectedSource] = useState(null);
  const [sources, setSources] = useState([]);
  const [error, setError] = useState('');
  const [progress, setProgress] = useState('');
  
  const mediaRecorder = useRef(null);
  const recordedChunks = useRef([]);
  
  // Get available screen sources
  const getSources = async () => {
    try {
      setIsPreparing(true);
      setError('');
      const availableSources = await window.electron.getDesktopSources();
      setSources(availableSources);
      setIsPreparing(false);
    } catch (err) {
      setError(`Failed to get sources: ${err.message}`);
      setIsPreparing(false);
    }
  };
  
  const handleSourceChange = (e) => {
    const sourceId = e.target.value;
    setSelectedSource(sourceId);
  };
  
  const startRecording = async () => {
    if (!selectedSource) {
      setError('Please select a source to record');
      return;
    }

    try {
      setError('');
      setProgress('Initializing recording...');
      
      // Get the media stream for the selected source
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          mandatory: {
            chromeMediaSource: 'desktop'
          }
        },
        video: {
          mandatory: {
            chromeMediaSource: 'desktop',
            chromeMediaSourceId: selectedSource,
            minWidth: 640,
            maxWidth: 1280,
            minHeight: 480,
            maxHeight: 720
          }
        }
      });
      
      // Create a MediaRecorder instance
      mediaRecorder.current = new MediaRecorder(stream, {
        mimeType: 'video/webm; codecs=vp9'
      });
      
      // Event handler for data available
      mediaRecorder.current.ondataavailable = (e) => {
        if (e.data.size > 0) {
          recordedChunks.current.push(e.data);
        }
      };
      
      // Event handler for when recording stops
      mediaRecorder.current.onstop = async () => {
        try {
          setProgress('Processing recording...');
          
          // Create a Blob from the recorded chunks
          const blob = new Blob(recordedChunks.current, {
            type: 'video/webm'
          });
          
          // Convert the Blob to an ArrayBuffer
          const buffer = await blob.arrayBuffer();
          
          // Save the recording to a temporary file
          setProgress('Saving recording...');
          const saveResult = await window.electron.saveRecording(buffer);
          
          if (saveResult.success) {
            // Convert the video to a GIF
            setProgress('Converting to GIF...');
            const gifResult = await window.electron.convertToGif(saveResult.filePath);
            
            // Create a data URL for the GIF
            const gifData = `file://${gifResult}`;
            
            // Notify parent component that the GIF is ready
            onGifReady(gifData);
            
            setProgress('');
          } else {
            setError(`Failed to save recording: ${saveResult.message}`);
            setProgress('');
          }
        } catch (err) {
          setError(`Error processing recording: ${err.message}`);
          setProgress('');
        }
        
        // Clean up
        recordedChunks.current = [];
        stream.getTracks().forEach(track => track.stop());
        setIsRecording(false);
      };
      
      // Start recording
      mediaRecorder.current.start();
      setIsRecording(true);
      setProgress('Recording...');
    } catch (err) {
      setError(`Failed to start recording: ${err.message}`);
      setProgress('');
    }
  };
  
  const stopRecording = () => {
    if (mediaRecorder.current && isRecording) {
      mediaRecorder.current.stop();
      setProgress('Stopping recording...');
    }
  };
  
  // Initialize sources when component mounts
  React.useEffect(() => {
    getSources();
  }, []);
  
  return (
    <div className="recorder-container mt-3">
      <h5>Screen Recorder</h5>
      
      {error && <div className="alert alert-danger">{error}</div>}
      {progress && <div className="alert alert-info">{progress}</div>}
      
      <div className="source-select">
        <label htmlFor="source-select">Select Source:</label>
        <select 
          id="source-select" 
          className="form-select" 
          onChange={handleSourceChange} 
          disabled={isRecording || isPreparing}
        >
          <option value="">Select a screen or window to record</option>
          {sources.map(source => (
            <option key={source.id} value={source.id}>
              {source.name}
            </option>
          ))}
        </select>
      </div>
      
      <div className="d-grid gap-2">
        {!isRecording ? (
          <button 
            className="btn btn-primary" 
            onClick={startRecording} 
            disabled={!selectedSource || isPreparing}
          >
            <i className="fas fa-record-vinyl"></i> Start Recording
          </button>
        ) : (
          <button 
            className="btn btn-recording" 
            onClick={stopRecording}
          >
            <i className="fas fa-stop-circle"></i> Stop Recording
          </button>
        )}
        
        <button 
          className="btn btn-secondary" 
          onClick={getSources} 
          disabled={isRecording || isPreparing}
        >
          <i className="fas fa-sync"></i> Refresh Sources
        </button>
      </div>
      
      <p className="small mt-2">
        <i className="fas fa-info-circle"></i> The recording will capture the selected screen/window and system audio. After recording, it will be converted to a GIF and added to the flashcard.
      </p>
    </div>
  );
}

export default Recorder;
