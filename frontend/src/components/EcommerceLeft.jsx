import React, { useState, useEffect } from 'react';
import { 
  ShoppingBag, 
  UploadCloud, 
  FileText, 
  Mic, 
  CheckCircle2, 
  AlertTriangle,
  ArrowRight,
  ShieldCheck,
  RotateCcw
} from 'lucide-react';

export default function EcommerceLeft({ 
  onSubmitClaim, 
  isLoading, 
  activeScenario, 
  onSelectScenario, 
  scenarios 
}) {
  const [returnType, setReturnType] = useState('Return');
  const [returnReason, setReturnReason] = useState('Defective / Broken Zipper');
  const [customerText, setCustomerText] = useState(
    'My leather jacket has a broken zipper on the front opening. It arrived in this state and cannot be zipped up.'
  );

  // Custom Upload States (Scenario 4)
  const [customProductName, setCustomProductName] = useState('Leather Jacket');
  const [customProductPrice, setCustomProductPrice] = useState(2499);
  const [customImageBase64, setCustomImageBase64] = useState(null);
  const [customImagePreview, setCustomImagePreview] = useState(null);
  const [customImageName, setCustomImageName] = useState('Click to Browse Image');
  const [customImageMimeType, setCustomImageMimeType] = useState('image/jpeg');
  const [customImageSize, setCustomImageSize] = useState('JPEG / PNG / WEBP');
  const [uploadError, setUploadError] = useState(null);
  
  const [customInvoiceName, setCustomInvoiceName] = useState('Click to Browse Invoice PDF');
  const [customInvoiceSize, setCustomInvoiceSize] = useState('PDF / Receipt Document');
  const [customInvoiceBase64, setCustomInvoiceBase64] = useState(null);

  const [customAudioName, setCustomAudioName] = useState('Click to Browse Voice File');
  const [customAudioSize, setCustomAudioSize] = useState('WAV / MP3 Voice Note');
  const [customAudioBase64, setCustomAudioBase64] = useState(null);

  // Sync form defaults when scenario changes
  useEffect(() => {
    setUploadError(null);
    if (activeScenario === 'clean_match') {
      setCustomerText('The front metal zipper is broken and will not close. Requesting replacement.');
    } else if (activeScenario === 'subtle_discrepancy') {
      setCustomerText('The zipper catches and there is an unstitched seam on the left collar.');
    } else if (activeScenario === 'custom_upload') {
      setCustomerText('The product I received does not match expectations and has defects.');
    } else {
      setCustomerText('My leather jacket has a broken zipper on the front opening. It arrived in this state and cannot be zipped up.');
    }
  }, [activeScenario]);

  const MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB
  const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp'];

  const handleFileSelect = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const fileType = (file.type || '').toLowerCase();
    const ext = file.name.split('.').pop()?.toLowerCase() || '';
    const validExt = ['jpg', 'jpeg', 'png', 'webp'].includes(ext);

    if (!ALLOWED_IMAGE_TYPES.includes(fileType) && !validExt) {
      setUploadError('Unsupported image format. Please select a JPEG, JPG, PNG, or WEBP photograph.');
      e.target.value = '';
      return;
    }

    if (file.size > MAX_IMAGE_SIZE_BYTES) {
      setUploadError(`Image is too large (${(file.size / (1024 * 1024)).toFixed(1)} MB). Maximum allowed size is 10 MB.`);
      e.target.value = '';
      return;
    }

    setUploadError(null);
    const normalizedMime = fileType === 'image/jpg' ? 'image/jpeg' : (fileType || (ext === 'png' ? 'image/png' : ext === 'webp' ? 'image/webp' : 'image/jpeg'));
    setCustomImageName(file.name);
    setCustomImageMimeType(normalizedMime);
    setCustomImageSize(`${(file.size / 1024).toFixed(0)} KB • ${normalizedMime.split('/')[1].toUpperCase()}`);

    const reader = new FileReader();
    reader.onload = (event) => {
      const base64 = event.target.result;
      setCustomImageBase64(base64);
      setCustomImagePreview(base64);
    };
    reader.onerror = () => {
      setUploadError('Failed to read the selected image file.');
    };
    reader.readAsDataURL(file);
  };

  const handleInvoiceSelect = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      setCustomInvoiceName(file.name);
      setCustomInvoiceSize(`${(file.size / 1024).toFixed(0)} KB • Uploaded PDF`);
      const reader = new FileReader();
      reader.onload = (event) => {
        setCustomInvoiceBase64(event.target.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleAudioSelect = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      setCustomAudioName(file.name);
      setCustomAudioSize(`${(file.size / 1024).toFixed(0)} KB • Audio Note`);
      const reader = new FileReader();
      reader.onload = (event) => {
        setCustomAudioBase64(event.target.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const isCustom = activeScenario === 'custom_upload';
    if (isCustom && !customImageBase64) {
      setUploadError('Please select a real photograph (JPEG, PNG, or WEBP) from your computer before submitting.');
      return;
    }
    setUploadError(null);
    onSubmitClaim({
      order_id: isCustom ? 'OD-CUSTOM' : activeScenario === 'clean_match' ? 'OD-10482' : activeScenario === 'subtle_discrepancy' ? 'OD-55912' : 'OD-98241',
      item_name: isCustom ? customProductName : 'Leather Jacket',
      product_price: isCustom ? parseFloat(customProductPrice) || 2499.0 : 2499.0,
      customer_name: 'Rahul Sharma',
      request_type: returnType,
      return_reason: returnReason,
      customer_description: customerText,
      image_filename: isCustom ? customImageName : activeScenario === 'fraud_mismatch' ? 'denim_jeans_evidence.jpg' : 'leather_jacket_evidence.jpg',
      image_base64: isCustom ? customImageBase64 : null,
      image_mime_type: isCustom ? customImageMimeType : 'image/jpeg',
      invoice_filename: isCustom ? customInvoiceName : 'invoice_OD98241.pdf',
      invoice_base64: isCustom ? customInvoiceBase64 : null,
      audio_filename: isCustom ? customAudioName : 'customer_voice_claim.wav',
      audio_base64: isCustom ? customAudioBase64 : null,
      scenario_id: activeScenario
    });
  };



  return (
    <div className="ecommerce-container">
      {/* Scenario Selector Bar for Teacher / Presentation */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
            Mid-Semester Demo Scenarios
          </span>
          <span style={{ fontSize: '0.72rem', color: '#6366f1', fontWeight: 600 }}>
            Simulate Cases
          </span>
        </div>
        <div className="scenario-selector">
          <button 
            type="button"
            className={`scenario-btn ${activeScenario === 'fraud_mismatch' ? 'active' : ''}`}
            onClick={() => onSelectScenario('fraud_mismatch')}
          >
            <AlertTriangle size={13} color={activeScenario === 'fraud_mismatch' ? '#fff' : '#ef4444'} />
            Contradiction (Fraud Test)
          </button>
          <button 
            type="button"
            className={`scenario-btn ${activeScenario === 'clean_match' ? 'active' : ''}`}
            onClick={() => onSelectScenario('clean_match')}
          >
            <CheckCircle2 size={13} color={activeScenario === 'clean_match' ? '#fff' : '#10b981'} />
            Consensus (Clean Return)
          </button>
          <button 
            type="button"
            className={`scenario-btn ${activeScenario === 'subtle_discrepancy' ? 'active' : ''}`}
            onClick={() => onSelectScenario('subtle_discrepancy')}
          >
            <RotateCcw size={13} color={activeScenario === 'subtle_discrepancy' ? '#fff' : '#f59e0b'} />
            Ambiguity (Recheck)
          </button>
          <button 
            type="button"
            className={`scenario-btn ${activeScenario === 'custom_upload' ? 'active' : ''}`}
            onClick={() => onSelectScenario('custom_upload')}
            style={{
              background: activeScenario === 'custom_upload' ? '#a855f7' : 'transparent',
              color: activeScenario === 'custom_upload' ? '#fff' : 'var(--text-secondary)'
            }}
          >
            <UploadCloud size={13} color={activeScenario === 'custom_upload' ? '#fff' : '#c084fc'} />
            Custom Live Upload 📁
          </button>
        </div>
      </div>

      {/* Product Information Card */}
      <div className="product-card">
        <div className="product-img-wrapper">
          <img 
            src={activeScenario === 'custom_upload' && customImagePreview ? customImagePreview : "/leather_jacket.jpg"} 
            alt="Product" 
            className="product-img"
            onError={(e) => {
              e.target.style.display = 'none';
            }}
          />
        </div>
        <div className="product-details">
          <div className="product-order-tag">
            {activeScenario === 'custom_upload' ? 'CUSTOM DEMONSTRATION MODE' : 'ORDER #OD-98241 • DELIVERED 2 DAYS AGO'}
          </div>

          {activeScenario === 'custom_upload' ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', margin: '4px 0' }}>
              <input
                type="text"
                className="form-select"
                style={{ padding: '6px 10px', fontSize: '0.9rem', fontWeight: 700 }}
                value={customProductName}
                onChange={(e) => setCustomProductName(e.target.value)}
                placeholder="Product Name (e.g. Rolex Watch, iPhone, Sneakers)"
              />
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ fontSize: '0.8rem', color: '#10b981', fontWeight: 700 }}>₹</span>
                <input
                  type="number"
                  className="form-select"
                  style={{ padding: '4px 8px', fontSize: '0.8rem', width: '110px' }}
                  value={customProductPrice}
                  onChange={(e) => setCustomProductPrice(e.target.value)}
                  placeholder="Price"
                />
              </div>
            </div>
          ) : (
            <>
              <div className="product-name">
                Urban Rider Premium Leather Jacket
              </div>
              <div className="product-price-row">
                <span className="price-current">₹2,499</span>
                <span className="price-original">₹4,999</span>
                <span className="price-discount">50% OFF</span>
              </div>
            </>
          )}

          <div className="customer-info-tag">
            Customer: <strong style={{ color: 'var(--text-primary)' }}>Rahul Sharma</strong> (Verified Buyer)
          </div>
        </div>
      </div>

      {/* Return Request Form */}
      <form className="return-form" onSubmit={handleSubmit}>
        {/* Request Type Switcher */}
        <div className="form-group">
          <label className="form-label">
            <span>Select Resolution Option</span>
            <span style={{ fontSize: '0.7rem', color: '#10b981' }}>Eligible for Instant Processing</span>
          </label>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
            <button
              type="button"
              className="scenario-btn"
              style={{
                justifyContent: 'center',
                background: returnType === 'Return' ? 'rgba(99, 102, 241, 0.2)' : 'rgba(255, 255, 255, 0.03)',
                borderColor: returnType === 'Return' ? '#6366f1' : 'var(--border-subtle)',
                borderWidth: '1px',
                borderStyle: 'solid',
                color: returnType === 'Return' ? 'var(--text-primary)' : 'var(--text-secondary)'
              }}
              onClick={() => setReturnType('Return')}
            >
              Return & Refund (₹{activeScenario === 'custom_upload' ? customProductPrice : 2499})
            </button>
            <button
              type="button"
              className="scenario-btn"
              style={{
                justifyContent: 'center',
                background: returnType === 'Exchange' ? 'rgba(99, 102, 241, 0.2)' : 'rgba(255, 255, 255, 0.03)',
                borderColor: returnType === 'Exchange' ? '#6366f1' : 'var(--border-subtle)',
                borderWidth: '1px',
                borderStyle: 'solid',
                color: returnType === 'Exchange' ? 'var(--text-primary)' : 'var(--text-secondary)'
              }}
              onClick={() => setReturnType('Exchange')}
            >
              Exchange Size / Item
            </button>

          </div>
        </div>

        {/* Reason Dropdown */}
        <div className="form-group">
          <label className="form-label">
            <span>Return Reason</span>
          </label>
          <select 
            className="form-select"
            value={returnReason}
            onChange={(e) => setReturnReason(e.target.value)}
          >
            <option value="Defective / Broken Zipper">Defective / Broken Zipper</option>
            <option value="Wrong Item Received">Wrong Item Received</option>
            <option value="Size Does Not Fit">Size Does Not Fit</option>
            <option value="Quality Not as Described">Quality Not as Described</option>
            <option value="Different Product in Box">Different Product in Box</option>
          </select>
        </div>

        {/* Customer Statement */}
        <div className="form-group">
          <label className="form-label">
            <span>Customer Claim Statement</span>
            <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Text Modality Input</span>
          </label>
          <textarea 
            className="form-textarea"
            value={customerText}
            onChange={(e) => setCustomerText(e.target.value)}
            rows={3}
          />
        </div>

        {/* Multi-Modal Evidence Uploads */}
        <div className="form-group">
          <label className="form-label">
            <span>Customer Evidence Attachments (Multi-Modal Inputs)</span>
            <span style={{ fontSize: '0.7rem', color: '#6366f1' }}>
              {activeScenario === 'custom_upload' ? '📁 Click Boxes or Buttons Below' : '3 Modalities Attached'}
            </span>
          </label>

          {activeScenario === 'custom_upload' && (
            <div style={{
              display: 'flex',
              gap: '6px',
              marginBottom: '10px',
              flexWrap: 'wrap'
            }}>
              <button
                type="button"
                onClick={() => document.getElementById('custom-image-file-input')?.click()}
                style={{
                  flex: 1,
                  minWidth: '100px',
                  padding: '6px 8px',
                  background: 'rgba(168, 85, 247, 0.12)',
                  border: '1px solid rgba(168, 85, 247, 0.4)',
                  borderRadius: '6px',
                  color: '#c084fc',
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '4px'
                }}
              >
                📸 Choose Image
              </button>
              <button
                type="button"
                onClick={() => document.getElementById('custom-invoice-file-input')?.click()}
                style={{
                  flex: 1,
                  minWidth: '100px',
                  padding: '6px 8px',
                  background: 'rgba(16, 185, 129, 0.12)',
                  border: '1px solid rgba(16, 185, 129, 0.4)',
                  borderRadius: '6px',
                  color: '#34d399',
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '4px'
                }}
              >
                📄 Choose Invoice
              </button>
              <button
                type="button"
                onClick={() => document.getElementById('custom-audio-file-input')?.click()}
                style={{
                  flex: 1,
                  minWidth: '100px',
                  padding: '6px 8px',
                  background: 'rgba(99, 102, 241, 0.12)',
                  border: '1px solid rgba(99, 102, 241, 0.4)',
                  borderRadius: '6px',
                  color: '#818cf8',
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '4px'
                }}
              >
                🎤 Choose Audio
              </button>
            </div>
          )}
          
          <div className="evidence-grid">
            {/* Hidden native file input */}
            <input 
              type="file" 
              id="custom-image-file-input" 
              accept="image/jpeg,image/jpg,image/png,image/webp" 
              style={{ display: 'none' }} 
              onChange={handleFileSelect} 
            />

            {/* Image Upload Box */}
            <div 
              className="evidence-box active-evidence"
              style={{ cursor: activeScenario === 'custom_upload' ? 'pointer' : 'default' }}
              onClick={() => {
                if (activeScenario === 'custom_upload') {
                  document.getElementById('custom-image-file-input')?.click();
                }
              }}
              title={activeScenario === 'custom_upload' ? 'Click to browse an image from your computer' : 'Image evidence'}
            >
              {activeScenario === 'custom_upload' && !customImagePreview ? (
                <UploadCloud size={26} className="evidence-icon" style={{ color: '#c084fc' }} />
              ) : (
                <img 
                  src={
                    activeScenario === 'custom_upload' 
                      ? customImagePreview
                      : (activeScenario === 'fraud_mismatch' ? '/denim_jeans.jpg' : '/leather_jacket.jpg')
                  } 
                  alt="Evidence Upload" 
                  className="evidence-preview-img"
                />
              )}
              <div className="evidence-name" style={{ maxWidth: '100px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={activeScenario === 'custom_upload' ? customImageName : ''}>
                {activeScenario === 'custom_upload' ? customImageName : (activeScenario === 'fraud_mismatch' ? 'photo_upload.jpg' : 'damage_proof.jpg')}
              </div>
              <div className="evidence-sub">
                {activeScenario === 'custom_upload' ? customImageSize : (activeScenario === 'fraud_mismatch' ? 'Uploaded Denim Jeans' : 'Leather Jacket Proof')}
              </div>
              <span style={{ 
                fontSize: '0.62rem', 
                color: activeScenario === 'custom_upload' ? '#c084fc' : (activeScenario === 'fraud_mismatch' ? '#ef4444' : '#10b981'), 
                background: activeScenario === 'custom_upload' ? 'rgba(168, 85, 247, 0.15)' : (activeScenario === 'fraud_mismatch' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(16, 185, 129, 0.15)'), 
                padding: '1px 5px', 
                borderRadius: '3px',
                marginTop: '2px'
              }}>
                {activeScenario === 'custom_upload' ? '⚡ Live File Picker' : (activeScenario === 'fraud_mismatch' ? 'Visual Contradiction' : 'Visual Match')}
              </span>
            </div>

            {/* Hidden native invoice and audio file inputs */}
            <input 
              type="file" 
              id="custom-invoice-file-input" 
              accept=".pdf,.doc,.docx,.png,.jpg,.jpeg,.txt" 
              style={{ display: 'none' }} 
              onChange={handleInvoiceSelect} 
            />
            <input 
              type="file" 
              id="custom-audio-file-input" 
              accept="audio/*,.wav,.mp3,.m4a,.ogg" 
              style={{ display: 'none' }} 
              onChange={handleAudioSelect} 
            />

            {/* Document / Invoice Box */}
            <div 
              className="evidence-box active-evidence"
              style={{ cursor: activeScenario === 'custom_upload' ? 'pointer' : 'default' }}
              onClick={() => {
                if (activeScenario === 'custom_upload') {
                  document.getElementById('custom-invoice-file-input')?.click();
                }
              }}
              title={activeScenario === 'custom_upload' ? 'Click to browse an invoice PDF from your computer' : 'Invoice document'}
            >
              <FileText size={26} className="evidence-icon" />
              <div className="evidence-name" style={{ maxWidth: '100px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {activeScenario === 'custom_upload' ? customInvoiceName : 'invoice_OD98241.pdf'}
              </div>
              <div className="evidence-sub">
                {activeScenario === 'custom_upload' ? customInvoiceSize : '142 KB • GST Verified'}
              </div>
              <span style={{ 
                fontSize: '0.62rem', 
                color: activeScenario === 'custom_upload' ? '#10b981' : '#10b981', 
                background: 'rgba(16, 185, 129, 0.15)', 
                padding: '1px 5px', 
                borderRadius: '3px',
                marginTop: '2px'
              }}>
                {activeScenario === 'custom_upload' ? '⚡ Live Doc Picker' : 'Doc OCR Attached'}
              </span>
            </div>

            {/* Audio / Voice Box */}
            <div 
              className="evidence-box active-evidence"
              style={{ cursor: activeScenario === 'custom_upload' ? 'pointer' : 'default' }}
              onClick={() => {
                if (activeScenario === 'custom_upload') {
                  document.getElementById('custom-audio-file-input')?.click();
                }
              }}
              title={activeScenario === 'custom_upload' ? 'Click to browse a voice note from your computer' : 'Customer audio statement'}
            >
              <Mic size={26} className="evidence-icon" style={{ color: '#a855f7' }} />
              <div className="evidence-name" style={{ maxWidth: '100px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {activeScenario === 'custom_upload' ? customAudioName : 'voice_claim.wav'}
              </div>
              <div className="evidence-sub">
                {activeScenario === 'custom_upload' ? customAudioSize : '00:05 • 16kHz PCM'}
              </div>
              <span style={{ 
                fontSize: '0.62rem', 
                color: '#a855f7', 
                background: 'rgba(168, 85, 247, 0.15)', 
                padding: '1px 5px', 
                borderRadius: '3px',
                marginTop: '2px'
              }}>
                {activeScenario === 'custom_upload' ? '⚡ Live Audio Picker' : 'Audio Modality'}
              </span>
            </div>
          </div>
        </div>

        {uploadError && (
          <div style={{
            padding: '8px 12px',
            borderRadius: '8px',
            background: 'rgba(239, 68, 68, 0.14)',
            border: '1px solid rgba(239, 68, 68, 0.4)',
            color: '#ef4444',
            fontSize: '0.78rem',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}>
            <AlertTriangle size={15} color="#ef4444" style={{ flexShrink: 0 }} />
            <span>{uploadError}</span>
          </div>
        )}

        {/* Submit Return Button */}
        <button 
          type="submit" 
          className="submit-return-btn"
          disabled={isLoading}
          id="submit-return-button"
        >
          {isLoading ? (
            <>
              <div className="loading-spinner" />
              {activeScenario === 'custom_upload' ? 'Analyzing Image with Gemini Vision...' : 'Executing Multi-Agent Engine...'}
            </>
          ) : (
            <>
              SUBMIT RETURN REQUEST
              <ArrowRight size={18} />
            </>
          )}
        </button>
      </form>

      {/* Trust & Policy Badge */}
      <div style={{ 
        display: 'flex', 
        alignItems: 'center', 
        gap: '8px', 
        fontSize: '0.73rem', 
        color: 'var(--text-muted)',
        justifyContent: 'center' 
      }}>
        <ShieldCheck size={16} color="#10b981" />
        Protected by Real-Time Cross-Modal AI Fraud Prevention Architecture
      </div>
    </div>
  );
}
