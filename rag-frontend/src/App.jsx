import { useState } from 'react';
import './App.css';

const API_URL = 'http://127.0.0.1:8000';



function App() {
  const [clientId, setClientId] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [justSignedUp, setJustSignedUp] = useState(false);

  const [newUsername, setNewUsername] = useState('');
  const [signupMessage, setSignupMessage] = useState('');

  const [loginUsername, setLoginUsername] = useState('');
  const [loginKey, setLoginKey] = useState('');
  const [loginError, setLoginError] = useState('');

  const [content, setContent] = useState('');
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [status, setStatus] = useState('');
  const [loading, setLoading] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [copied, setCopied] = useState(false);

  const handleSignup = async () => {
    if (!newUsername) {
      setSignupMessage('Please enter a username.');
      return;
    }
    setSignupMessage('Creating account...');
    try {
      const res = await fetch(`${API_URL}/create-tenant`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: newUsername }),
      });
      const data = await res.json();
      if (data.error) {
        setSignupMessage(data.error);
        return;
      }
      setClientId(data.tenant_id);
      setApiKey(data.api_key);
      setIsLoggedIn(true);
      setJustSignedUp(true);
      setSignupMessage('');
    } catch (err) {
      setSignupMessage('Error creating account: ' + err.message);
    }
  };

const handleLogin = async () => {
  if (!loginUsername || !loginKey) {
    setLoginError('Please enter both your username and API key.');
    return;
  }
  setLoginError('Checking...');
  try {
    const res = await fetch(`${API_URL}/verify-key/${loginUsername}`, {
      headers: { 'x-api-key': loginKey },
    });
    const data = await res.json();
    if (!data.valid) {
      setLoginError('Incorrect username or API key.');
      return;
    }
    setClientId(loginUsername);
    setApiKey(loginKey);
    setJustSignedUp(false);
    setIsLoggedIn(true);
    setLoginError('');
  } catch (err) {
    setLoginError('Error verifying login: ' + err.message);
  }
};

  const handleLogout = () => {
    setIsLoggedIn(false);
    setJustSignedUp(false);
    setClientId('');
    setApiKey('');
    setAnswer('');
    setStatus('');
    setSignupMessage('');
    setNewUsername('');
    setLoginUsername('');
    setLoginKey('');
  };

  const handleCopyKey = () => {
    navigator.clipboard.writeText(apiKey);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleAddContent = async () => {
    if (!content) {
      setStatus('Please enter some content.');
      return;
    }
    setLoading(true);
    setStatus('Adding content...');
    try {
      const res = await fetch(`${API_URL}/add-content`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-api-key': apiKey,
        },
        body: JSON.stringify({ client_id: clientId, text: content }),
      });
      if (res.status === 401) {
        setStatus('Invalid API key. Please log in again.');
        setLoading(false);
        return;
      }
      const data = await res.json();
      setStatus(`Added ${data.chunks_added} chunks.`);
      setContent('');
    } catch (err) {
      setStatus('Error adding content: ' + err.message);
    }
    setLoading(false);
  };

  const handleFileUpload = async () => {
    if (!selectedFile) {
      setStatus('Please choose a file first.');
      return;
    }
    setLoading(true);
    setStatus('Uploading and processing file...');
    try {
      const formData = new FormData();
      formData.append('client_id', clientId);
      formData.append('file', selectedFile);

      const res = await fetch(`${API_URL}/upload-file`, {
        method: 'POST',
        headers: { 'x-api-key': apiKey },
        body: formData,
      });
      if (res.status === 401) {
        setStatus('Invalid API key. Please log in again.');
        setLoading(false);
        return;
      }
      const data = await res.json();
      if (data.error) {
        setStatus(data.error);
      } else {
        setStatus(`Uploaded "${data.filename}" — added ${data.chunks_added} chunks.`);
      }
      setSelectedFile(null);
    } catch (err) {
      setStatus('Error uploading file: ' + err.message);
    }
    setLoading(false);
  };

  const handleAsk = async () => {
    if (!question) {
      setStatus('Please enter a question.');
      return;
    }
    setLoading(true);
    setStatus('');
    setAnswer('');
    try {
      const res = await fetch(`${API_URL}/ask`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-api-key': apiKey,
        },
        body: JSON.stringify({ client_id: clientId, question: question }),
      });
      if (res.status === 401) {
        setStatus('Invalid API key. Please log in again.');
        setLoading(false);
        return;
      }
      const data = await res.json();
      setAnswer(data.answer);
    } catch (err) {
      setStatus('Error asking question: ' + err.message);
    }
    setLoading(false);
  };

  const styles = {
    page: {
      minHeight: '100vh',
      background: '#f4f6f8',
      fontFamily: "'Segoe UI', Roboto, Arial, sans-serif",
      padding: '40px 20px',
    },
    container: { maxWidth: '600px', margin: '0 auto' },
    card: {
      background: '#ffffff',
      borderRadius: '10px',
      padding: '28px',
      marginBottom: '24px',
      boxShadow: '0 1px 3px rgba(0,0,0,0.08)',
      border: '1px solid #e5e8eb',
    },
    header: {
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
      marginBottom: '24px',
    },
    title: { color: '#1a2b4c', fontSize: '28px', margin: 0 },
    label: {
      fontWeight: 600,
      color: '#333',
      display: 'block',
      marginBottom: '6px',
      fontSize: '14px',
    },
    input: {
      width: '100%',
      padding: '10px 12px',
      marginBottom: '12px',
      border: '1px solid #d1d5db',
      borderRadius: '6px',
      fontSize: '14px',
      boxSizing: 'border-box',
    },
    textarea: {
      width: '100%',
      padding: '10px 12px',
      marginBottom: '12px',
      border: '1px solid #d1d5db',
      borderRadius: '6px',
      fontSize: '14px',
      boxSizing: 'border-box',
      fontFamily: 'inherit',
    },
    button: {
      background: '#2563eb',
      color: '#fff',
      border: 'none',
      padding: '10px 18px',
      borderRadius: '6px',
      fontSize: '14px',
      fontWeight: 600,
      cursor: 'pointer',
    },
    buttonSecondary: {
      background: '#e5e7eb',
      color: '#333',
      border: 'none',
      padding: '8px 16px',
      borderRadius: '6px',
      fontSize: '13px',
      cursor: 'pointer',
    },
    answerBox: {
      background: '#eef2ff',
      border: '1px solid #c7d2fe',
      padding: '16px',
      borderRadius: '8px',
      marginTop: '12px',
    },
    statusText: {
      color: '#555',
      fontSize: '13px',
      marginTop: '8px',
      wordBreak: 'break-all',
    },
    keyBox: {
      background: '#fef9c3',
      border: '1px solid #fde047',
      borderRadius: '8px',
      padding: '16px',
      marginTop: '12px',
    },
    keyText: {
      fontFamily: 'monospace',
      fontSize: '13px',
      background: '#fff',
      padding: '10px',
      borderRadius: '6px',
      border: '1px solid #e5e7eb',
      wordBreak: 'break-all',
      marginTop: '8px',
      marginBottom: '10px',
    },
  };

  if (!isLoggedIn) {
    return (
      <div style={styles.page}>
        <div style={styles.container}>
          <h1 style={{ ...styles.title, textAlign: 'center', marginBottom: '32px' }}>
            RAG Agent Platform
          </h1>

          <div style={styles.card}>
            <h3 style={{ marginTop: 0, color: '#1a2b4c' }}>New here? Create an account</h3>
            <input
              style={styles.input}
              type="text"
              value={newUsername}
              onChange={(e) => setNewUsername(e.target.value)}
              placeholder="Choose a username"
            />
            <button style={styles.button} onClick={handleSignup}>Create Account</button>
            {signupMessage && <p style={styles.statusText}>{signupMessage}</p>}
          </div>

          <div style={styles.card}>
            <h3 style={{ marginTop: 0, color: '#1a2b4c' }}>Already have an account?</h3>
            <input
              style={styles.input}
              type="text"
              value={loginUsername}
              onChange={(e) => setLoginUsername(e.target.value)}
              placeholder="Username"
            />
            <input
              style={styles.input}
              type="password"
              value={loginKey}
              onChange={(e) => setLoginKey(e.target.value)}
              placeholder="Your API key"
            />
            <button style={styles.button} onClick={handleLogin}>Log In</button>
            {loginError && <p style={{ color: '#dc2626', fontSize: '13px' }}>{loginError}</p>}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div style={styles.page}>
      <div style={styles.container}>
        <div style={styles.header}>
          <h1 style={styles.title}>RAG Agent Platform</h1>
          <button style={styles.buttonSecondary} onClick={handleLogout}>Log Out</button>
        </div>
        <p style={{ color: '#666', marginTop: '-16px', marginBottom: '20px' }}>
          Logged in as <strong>{clientId}</strong>
        </p>

        {apiKey && justSignedUp && (
          <div style={styles.keyBox}>
            <strong style={{ color: '#854d0e' }}>⚠️ Save your API key now — it won't be shown again</strong>
            <div style={styles.keyText}>{apiKey}</div>
            <button style={styles.button} onClick={handleCopyKey}>
              {copied ? '✓ Copied!' : 'Copy Key'}
            </button>
          </div>
        )}

        <div style={styles.card}>
          <label style={styles.label}>Add Knowledge — Paste Text</label>
          <textarea
            style={styles.textarea}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Paste text to add to your knowledge base..."
            rows={5}
          />
          <button style={styles.button} onClick={handleAddContent} disabled={loading}>
            Add to Knowledge Base
          </button>
        </div>

        <div style={styles.card}>
          <label style={styles.label}>Add Knowledge — Upload File (.txt or .pdf)</label>
          <input
            style={styles.input}
            type="file"
            accept=".txt,.pdf"
            onChange={(e) => setSelectedFile(e.target.files[0])}
          />
          <button style={styles.button} onClick={handleFileUpload} disabled={loading}>
            Upload File
          </button>
        </div>

        <div style={styles.card}>
          <label style={styles.label}>Ask a Question</label>
          <input
            style={styles.input}
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="What does this company do?"
          />
          <button style={styles.button} onClick={handleAsk} disabled={loading}>
            Ask
          </button>

          {status && <p style={styles.statusText}>{status}</p>}
          {answer && (
            <div style={styles.answerBox}>
              <strong style={{ color: '#1a2b4c' }}>Answer:</strong>
              <p style={{ margin: '8px 0 0' }}>{answer}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;