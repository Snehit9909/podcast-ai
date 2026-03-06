import React from 'react';
import { useAudioStream } from './hooks/useAudioStream';
import PodcastStartPage from './components/PodcastStartPage';
import PodcastIntroPage from './components/PodcastIntroPage';
import PodcastHostUI from './components/PodcastHostUI';
import RetakeDashboard from './components/RetakeDashboard';

const App: React.FC = () => {
  const { isConnected, messages, connect, jumpToSection, currentSectionId, completedSectionIds, isThinking, isPlayingAudio } = useAudioStream();
  const [showRetakeDashboard, setShowRetakeDashboard] = React.useState(false);
  const [sections, setSections] = React.useState<{ id: string; title: string }[]>([]);

  // Fetch sections from backend
  React.useEffect(() => {
    fetch('http://localhost:8001/run-of-show')
      .then(r => r.json())
      .then(d => setSections(d.sections || []))
      .catch(() => {/* silently ignore if backend not running */});
  }, []);

  // Sync state with retake dashboard via BroadcastChannel and localStorage
  React.useEffect(() => {
    const channel = new BroadcastChannel('podcast_sync');
    
    // Update state for retake dashboard
    const state = {
      sections,
      messages,
      currentSectionId,
      completedSectionIds
    };
    
    // Save to localStorage
    localStorage.setItem('podcast_state', JSON.stringify(state));
    
    // Broadcast to other windows
    channel.postMessage({ type: 'UPDATE_STATE', data: state });
    
    // Listen for retake requests
    channel.onmessage = (event) => {
      if (event.data.type === 'RETAKE_SECTION') {
        jumpToSection(event.data.sectionId);
      } else if (event.data.type === 'REQUEST_STATE') {
        channel.postMessage({ type: 'UPDATE_STATE', data: state });
      }
    };
    
    return () => channel.close();
  }, [sections, messages, currentSectionId, completedSectionIds, jumpToSection]);

  const handleStartPodcast = (podcastTopic?: string) => {
    if (podcastTopic && podcastTopic.trim()) {
      connect(podcastTopic);
    }
  };

  const handleRetakeSection = (sectionId: string) => {
    jumpToSection(sectionId);
    setShowRetakeDashboard(false);
  };

  // Show start page if not connected and no messages
  if (!isConnected && messages.length === 0) {
    return <PodcastStartPage onStart={handleStartPodcast} />;
  }

  // Show intro page when connected but no messages yet (loading state)
  if (isConnected && messages.length === 0) {
    return <PodcastIntroPage introText="Connecting to podcast orchestrator..." />;
  }

  // Show intro page ONLY for the first orchestrator_intro message, then move to conversation
  if (messages.length === 1 && messages[0].type === 'orchestrator_intro') {
    return <PodcastIntroPage introText={messages[0].text} />;
  }

  // Show retake dashboard if requested
  if (showRetakeDashboard) {
    // Group messages by section
    const sectionsWithMessages = sections.map(section => ({
      ...section,
      status: completedSectionIds.includes(section.id) 
        ? 'completed' as const
        : section.id === currentSectionId 
        ? 'in_progress' as const 
        : 'pending' as const,
      messages: messages.filter(msg => msg.section_id === section.id),
      timestamp: new Date().toISOString()
    }));

    return (
      <RetakeDashboard
        sections={sectionsWithMessages}
        currentSectionId={currentSectionId}
        onRetakeSection={handleRetakeSection}
        onContinue={() => setShowRetakeDashboard(false)}
        conversationContext={messages}
      />
    );
  }

  // Show new podcast host UI for the conversation (once we have more than just intro)
  const speakers = [
    { name: 'Shellkode', role: 'implementer' },
    { name: 'AWS', role: 'platform' },
    { name: 'Medkart CEO', role: 'business' },
    { name: 'Medkart CTO', role: 'technical' }
  ];

  return (
    <div className="relative">
      <PodcastHostUI 
        messages={messages} 
        speakers={speakers}
        isThinking={isThinking}
        isPlayingAudio={isPlayingAudio}
      />
      
      {/* Floating Retake Dashboard Button */}
      {sections.length > 0 && (
        <button
          onClick={() => window.open('/retake-dashboard.html', 'retakeDashboard', 'width=1400,height=900')}
          className="fixed bottom-8 right-8 px-6 py-3 bg-gradient-to-r from-orange-500 to-red-500 text-white rounded-full font-semibold shadow-2xl hover:scale-110 transition-all z-50 flex items-center gap-2"
        >
          <span className="text-xl">🔄</span>
          Open Retake Dashboard
        </button>
      )}
    </div>
  );

  // Old UI (keeping as fallback, can be removed later)
  /*
  return (
    <div className="app-container">
      <header>
        <div className="logo">
          PodcastAI <span style={{ color: 'var(--accent-color)' }}>Orchestrator</span>
        </div>
        <div className="controls">
          {!isConnected ? (
            <>
              <input
                type="text"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="Enter podcast topic..."
                style={{
                  padding: '0.5rem 1rem',
                  borderRadius: '8px',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  background: 'rgba(255, 255, 255, 0.05)',
                  color: 'white',
                  marginRight: '1rem',
                  minWidth: '300px'
                }}
              />
              <button className="btn btn-primary" onClick={handleStartPodcast}>
                <Mic size={20} />
                Start Podcast
              </button>
            </>
          ) : (
            <button className="btn btn-danger" onClick={disconnect}>
              <MicOff size={20} />
              End Session
            </button>
          )}
        </div>
      </header>

      {error && (
        <div style={{ color: '#ff4d4d', textAlign: 'center', padding: '1rem', background: 'rgba(255, 77, 77, 0.1)', borderRadius: '12px' }}>
          {error}
        </div>
      )}

      <main className="main-content">
        <section className="transcript-panel">
          <div className="panel-header">
            <Podcast size={16} />
            Live Transcript
          </div>
          <div className="scroll-area" ref={scrollRef}>
            {messages.length === 0 && !isConnected && (
              <div style={{ color: 'var(--text-dim)', textAlign: 'center', marginTop: '40px' }}>
                Press "Start Podcast" and speak into your mic.
              </div>
            )}
            {messages.map((msg, idx) => {
              const isOrchestrator = msg.type?.startsWith('orchestrator_');
              const isIntervention = ['orchestrator_redirect', 'orchestrator_interrupt', 'orchestrator_topic_switch'].includes(msg.type || '');
              const isSectionChange = msg.type === 'section_changed';

              return (
                <div key={idx} className={`utterance ${isOrchestrator ? 'orchestrator' : ''} ${isIntervention ? 'intervention' : ''}${isSectionChange ? ' section-change' : ''}`}>
                  <div className="speaker-label">
                    {isOrchestrator && <MessageCircle size={14} />}
                    {isIntervention && <AlertCircle size={14} />}
                    {msg.type === 'agent_response' && <Zap size={14} />}
                    {isSectionChange
                      ? 'Director'
                      : isOrchestrator
                        ? 'Orchestrator'
                        : msg.type === 'transcript' && msg.speaker_role
                          ? `${msg.speaker_name} (${msg.speaker_role})`
                          : msg.speaker_name || 'System'}
                    {msg.type !== 'transcript' && msg.speaker_role && (
                      <span style={{opacity: 0.6, marginLeft: '0.5rem'}}>({msg.speaker_role})</span>
                    )}
                  </div>
                  <div className="text-content">
                    {msg.type === 'orchestrator_intro' && msg.text}
                    {msg.type === 'orchestrator_question' && (
                      <>
                        <strong>To {msg.speaker_name}:</strong> {msg.question}
                        {msg.turn_number && <span style={{opacity: 0.5, marginLeft: '0.5rem'}}>Turn {msg.turn_number}</span>}
                      </>
                    )}
                    {msg.type === 'orchestrator_redirect' && (
                      <span style={{color: '#ffa500'}}>🔄 {msg.message}</span>
                    )}
                    {msg.type === 'orchestrator_interrupt' && (
                      <span style={{color: '#ff6b6b'}}>✋ {msg.message}</span>
                    )}
                    {msg.type === 'orchestrator_topic_switch' && (
                      <span style={{color: '#ff6b6b'}}>🔀 {msg.message}</span>
                    )}
                    {msg.type === 'orchestrator_wrapup' && (
                      <div>
                        <div>{msg.text}</div>
                        {msg.total_turns && (
                          <div style={{marginTop: '0.5rem', opacity: 0.6, fontSize: '0.9rem'}}>
                            Total turns: {msg.total_turns}
                          </div>
                        )}
                      </div>
                    )}
                    {isSectionChange && (
                      <span style={{ color: '#a78bfa' }}>
                        Section: {msg.section_title || msg.speaker_id || ''}
                      </span>
                    )}
                    {msg.type === 'transcript' && msg.text}
                    {msg.type === 'agent_response' && msg.response}
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        <section className="agent-panel">
          <div className={`agent-avatar ${isThinking || isPlayingAudio ? 'pulse' : ''}`}>
            <Podcast size={48} color="white" />
          </div>
          <div className="agent-status">
            {isPlayingAudio ? (
              <>
                🔊 Orchestrator is speaking
                <div className="thinking-indicator">
                  <div className="dot"></div>
                  <div className="dot"></div>
                  <div className="dot"></div>
                </div>
              </>
            ) : isThinking ? (
              <>
                Orchestrator is thinking
                <div className="thinking-indicator">
                  <div className="dot"></div>
                  <div className="dot"></div>
                  <div className="dot"></div>
                </div>
              </>
            ) : isConnected ? (
              'Listening & Managing...'
            ) : (
              'Off-air'
            )}
          </div>
          <div style={{ marginTop: '20px', color: 'var(--text-dim)', fontSize: '0.9rem' }}>
            <strong>4 Personas:</strong>
            <div style={{ marginTop: '0.5rem', lineHeight: '1.6' }}>
              • Shellkode (implementer)<br />
              • AWS (platform)<br />
              • Medkart CEO<br />
              • Medkart CTO
            </div>
            <div style={{ marginTop: '1rem', fontSize: '0.85rem', opacity: 0.7 }}>
              Speakers will introduce themselves
            </div>
          </div>
        </section>

        {sections.length > 0 && (
          <section className="director-panel">
            <div className="panel-header">Director Controls</div>
            <div className="section-list">
              {sections.map((s, idx) => {
                const isCurrent = s.id === currentSectionId;
                const isCompleted = completedSectionIds.includes(s.id);
                return (
                  <button
                    key={s.id}
                    className={`section-btn${isCurrent ? ' active' : ''}${isCompleted ? ' completed' : ''}`}
                    onClick={() => isConnected && jumpToSection(s.id)}
                    disabled={!isConnected}
                    title={s.title}
                  >
                    <span className="section-num">Q{idx + 1}</span>
                    <span className="section-title-text">{s.title}</span>
                    {isCurrent && <span className="badge current">●</span>}
                    {isCompleted && !isCurrent && <span className="badge done">✓</span>}
                  </button>
                );
              })}
            </div>
          </section>
        )}
      </main>
    </div>
  );
  */
};

export default App;
