import React, { useEffect, useRef, useState } from 'react';
import { Camera, ImagePlus, RefreshCw, Sparkles, Upload, VideoOff } from 'lucide-react';

export default function ImageUploader({ onClassify, isLoading }) {
  const [mode, setMode] = useState('upload');
  const [dragActive, setDragActive] = useState(false);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [cameraError, setCameraError] = useState('');
  const [cameraActive, setCameraActive] = useState(false);

  const fileInputRef = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  useEffect(() => {
    return () => {
      stopCamera();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleModeSwitch = async (nextMode) => {
    setMode(nextMode);
    setCameraError('');
    if (nextMode === 'upload') {
      stopCamera();
    } else {
      await startCamera();
    }
  };

  const startCamera = async () => {
    setCameraError('');
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError('Camera capture is not supported in this browser.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 640 }, height: { ideal: 480 } },
      });
      streamRef.current = stream;
      setCameraActive(true);
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch (err) {
      setCameraError(`Unable to access camera: ${err.message}`);
      setCameraActive(false);
    }
  };

  const handleFileSelection = (file) => {
    if (!file) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFileSelection(file);
  };

  const handleUploadSubmit = () => {
    if (!selectedFile || isLoading) return;
    onClassify(selectedFile, 'upload', selectedFile.name);
  };

  const handleCaptureAndClassify = () => {
    if (!videoRef.current || !cameraActive || isLoading) return;
    const video = videoRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        if (previewUrl) URL.revokeObjectURL(previewUrl);
        setPreviewUrl(URL.createObjectURL(blob));
        onClassify(blob, 'camera', `camera-${Date.now()}.jpg`);
      },
      'image/jpeg',
      0.92
    );
  };

  return (
    <section className="card uploader-card">
      <div className="card-header">
        <div>
          <h2>Input Waste Image</h2>
          <p className="muted">Upload a photo or capture live from your webcam</p>
        </div>
        <div className="segmented-control">
          <button
            type="button"
            className={mode === 'upload' ? 'active' : ''}
            onClick={() => handleModeSwitch('upload')}
          >
            <Upload size={15} />
            Upload
          </button>
          <button
            type="button"
            className={mode === 'camera' ? 'active' : ''}
            onClick={() => handleModeSwitch('camera')}
          >
            <Camera size={15} />
            Camera
          </button>
        </div>
      </div>

      {mode === 'upload' ? (
        <>
          <div
            className={`dropzone ${dragActive ? 'drag-active' : ''}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') fileInputRef.current?.click();
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              hidden
              onChange={(e) => handleFileSelection(e.target.files?.[0])}
            />
            {previewUrl ? (
              <img src={previewUrl} alt="Waste item preview" className="preview-image" />
            ) : (
              <div className="dropzone-placeholder">
                <ImagePlus size={40} />
                <p><strong>Click to browse</strong> or drag and drop an image</p>
                <span>Supports JPG, PNG, WEBP up to 10 MB</span>
              </div>
            )}
          </div>

          <div className="uploader-actions">
            {selectedFile && (
              <span className="file-meta">
                {selectedFile.name} ({Math.round(selectedFile.size / 1024)} KB)
              </span>
            )}
            <button
              type="button"
              className="primary-btn"
              disabled={!selectedFile || isLoading}
              onClick={handleUploadSubmit}
            >
              <Sparkles size={16} />
              {isLoading ? 'Classifying...' : 'Classify Waste'}
            </button>
          </div>
        </>
      ) : (
        <div className="camera-panel">
          {cameraError ? (
            <div className="camera-error">
              <VideoOff size={32} />
              <p>{cameraError}</p>
              <button type="button" className="secondary-btn" onClick={startCamera}>
                <RefreshCw size={15} />
                Retry Camera
              </button>
            </div>
          ) : (
            <div className="video-wrapper">
              <video ref={videoRef} autoPlay playsInline muted className="video-feed" />
            </div>
          )}

          <div className="uploader-actions">
            <span className="file-meta">
              {cameraActive ? 'Live feed ready for snapshot' : 'Waiting for camera...'}
            </span>
            <button
              type="button"
              className="primary-btn"
              disabled={!cameraActive || isLoading}
              onClick={handleCaptureAndClassify}
            >
              <Camera size={16} />
              {isLoading ? 'Classifying...' : 'Capture & Classify'}
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
