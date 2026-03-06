import React, { useEffect, useRef, useState } from 'react';

interface Message {
  speaker_name?: string;
  speaker_role?: string;
  text?: string;
  question?: string;
  message?: string;
  response?: string;
  type?: string;
}

interface Speaker {
  name: string;
  role: string;
}

interface PodcastHostUIProps {
  messages: Message[];
  speakers?: Speaker[];
  isThinking?: boolean;
  isPlayingAudio?: boolean;
}

const PodcastHostUI: React.FC<PodcastHostUIProps> = ({ 
  messages, 
  speakers = [],
  isThinking = false,
  isPlayingAudio = false 
}) => {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [typingDots, setTypingDots] = useState(0);

  // Get the current active speaker from the last message
  const activeSpeaker = messages.length > 0 
    ? messages[messages.length - 1].speaker_name 
    : undefined;

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTo({
        top: scrollRef.current.scrollHeight,
        behavior: 'smooth'
      });
    }
  }, [messages]);

  // Typing indicator animation
  useEffect(() => {
    if (isThinking) {
      const interval = setInterval(() => {
        setTypingDots(prev => (prev + 1) % 4);
      }, 400);
      return () => clearInterval(interval);
    }
  }, [isThinking]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-cyan-50 to-blue-100 flex relative overflow-hidden">
      {/* Animated background elements */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none opacity-30">
        <div className="absolute top-20 left-20 w-64 h-64 bg-blue-400 rounded-full blur-3xl" style={{ animation: 'float 8s ease-in-out infinite' }}></div>
        <div className="absolute bottom-20 right-20 w-96 h-96 bg-cyan-400 rounded-full blur-3xl" style={{ animation: 'float 10s ease-in-out infinite 2s' }}></div>
      </div>

      {/* Left Sidebar - Speaker Avatars */}
      <div className="w-32 flex-shrink-0 flex flex-col gap-6 py-8 px-4 bg-white/20 backdrop-blur-md border-r border-white/30 relative z-10">
        {speakers.length > 0 ? (
          speakers.map((speaker, idx) => {
            const isActive = activeSpeaker === speaker.name;
            return (
              <div key={idx} className="relative flex flex-col items-center group">
                {/* Active speaker pulse effect */}
                {isActive && (
                  <>
                    <div 
                      className="absolute inset-0 rounded-full blur-xl animate-pulse"
                      style={{ 
                        width: '100px', 
                        height: '100px', 
                        top: '-10px', 
                        left: '-10px',
                        background: 'radial-gradient(circle, rgba(59, 130, 246, 0.6) 0%, rgba(6, 182, 212, 0.3) 100%)'
                      }}
                    ></div>
                    {/* Sound waves */}
                    <div className="absolute -right-2 top-1/2 transform -translate-y-1/2">
                      {[0, 1, 2].map(i => (
                        <div
                          key={i}
                          className="absolute w-1 bg-blue-500 rounded-full"
                          style={{
                            height: '8px',
                            left: `${i * 6}px`,
                            animation: `wave 1s ease-in-out infinite ${i * 0.15}s`
                          }}
                        ></div>
                      ))}
                    </div>
                  </>
                )}
                
                {/* Avatar circle */}
                <div className={`relative w-16 h-16 rounded-full bg-gradient-to-br from-white/80 to-white/60 backdrop-blur-sm border-2 flex items-center justify-center shadow-lg transition-all duration-300 ${
                  isActive ? 'scale-110 border-blue-400 shadow-blue-400/50' : 'border-blue-200 scale-100'
                }`}>
                  <svg className={`w-8 h-8 transition-colors ${isActive ? 'text-blue-600' : 'text-blue-400'}`} fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 9a3 3 0 100-6 3 3 0 000 6zm-7 9a7 7 0 1114 0H3z" clipRule="evenodd" />
                  </svg>
                </div>

                {/* Speaker name tooltip */}
                <div className={`mt-2 text-xs font-medium text-center transition-opacity ${
                  isActive ? 'text-blue-700 opacity-100' : 'text-gray-600 opacity-0 group-hover:opacity-100'
                }`}>
                  {speaker.name}
                </div>
              </div>
            );
          })
        ) : (
          // Default 4 avatars
          [1, 2, 3, 4].map((i) => (
            <div key={i} className="relative flex items-center justify-center">
              <div className="w-16 h-16 rounded-full bg-white/60 backdrop-blur-sm border-2 border-blue-300 flex items-center justify-center shadow-md">
                <svg className="w-8 h-8 text-blue-500" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 9a3 3 0 100-6 3 3 0 000 6zm-7 9a7 7 0 1114 0H3z" clipRule="evenodd" />
                </svg>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col py-8 pr-8 relative z-10">
        {/* Header with Avatar */}
        <div className="flex flex-col items-center mb-6">
          {/* Animated Avatar */}
          <div className="relative mb-3">
            {/* Multiple animated glow rings - subtle breathing effect */}
            <div 
              className="absolute inset-0 rounded-full bg-gradient-to-r from-blue-400 to-cyan-400 blur-3xl" 
              style={{ 
                width: '200px', 
                height: '200px', 
                top: '-36px', 
                left: '-36px',
                opacity: isPlayingAudio ? '0.3' : '0.15',
                animation: 'breathe 3s ease-in-out infinite'
              }}
            ></div>
            <div 
              className="absolute inset-0 rounded-full bg-gradient-to-r from-cyan-400 to-blue-500 blur-2xl" 
              style={{ 
                width: '160px', 
                height: '160px', 
                top: '-16px', 
                left: '-16px',
                opacity: isPlayingAudio ? '0.35' : '0.2',
                animation: 'breathe 3s ease-in-out infinite 0.5s'
              }}
            ></div>
            <div 
              className="absolute inset-0 rounded-full bg-gradient-to-r from-blue-500 to-cyan-500 blur-xl" 
              style={{ 
                width: '140px', 
                height: '140px', 
                top: '-6px', 
                left: '-6px',
                opacity: isPlayingAudio ? '0.4' : '0.25',
                animation: 'breathe 3s ease-in-out infinite 1s'
              }}
            ></div>
            
            {/* Main circle with enhanced gradient */}
            <div className="relative w-28 h-28 rounded-full bg-gradient-to-br from-blue-400 via-blue-500 to-cyan-500 shadow-2xl flex items-center justify-center p-1">
              <div className="w-full h-full rounded-full bg-gradient-to-br from-gray-800 to-gray-900 flex items-center justify-center shadow-inner">
                {/* Audio Waveform with glow */}
                <div className="flex items-center gap-1.5">
                  {[6, 12, 18, 24, 18, 12, 6].map((height, i) => (
                    <div
                      key={i}
                      className="w-1.5 bg-gradient-to-t from-blue-400 to-cyan-300 rounded-full shadow-lg"
                      style={{ 
                        height: `${height}px`,
                        animation: isPlayingAudio ? `wave 1.2s ease-in-out infinite ${i * 0.1}s` : 'none',
                        opacity: isPlayingAudio ? 1 : 0.5,
                        boxShadow: isPlayingAudio ? '0 0 10px rgba(96, 165, 250, 0.5)' : 'none'
                      }}
                    ></div>
                  ))}
                </div>
              </div>
            </div>
          </div>
          
          <h1 className="text-xl font-bold text-gray-800">KODEAI</h1>
          
          {/* Status indicator */}
          {(isThinking || isPlayingAudio) && (
            <div className="mt-2 px-4 py-1 bg-blue-100/80 backdrop-blur-sm rounded-full text-xs font-medium text-blue-700 flex items-center gap-2">
              {isPlayingAudio ? (
                <>
                  <span className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></span>
                  Speaking...
                </>
              ) : (
                <>
                  <span className="w-2 h-2 bg-orange-500 rounded-full animate-pulse"></span>
                  Thinking...
                </>
              )}
            </div>
          )}
        </div>

        {/* Chat Area */}
        <div className="flex-1 min-h-0">
          <div 
            ref={scrollRef}
            className="h-full bg-white/40 backdrop-blur-md rounded-3xl border border-white/50 p-6 overflow-y-auto shadow-xl"
            style={{ scrollBehavior: 'smooth' }}
          >
            <div className="space-y-6">
              {messages.map((msg, idx) => {
                const isAI = msg.type?.startsWith('orchestrator_') || msg.speaker_name === 'AI' || msg.question;
                const content = msg.text || msg.question || msg.message || msg.response || '';
                const displayName = isAI ? 'AI' : (msg.speaker_name || 'Speaker');
                const displayRole = isAI ? '' : msg.speaker_role;
                
                return (
                  <div 
                    key={idx} 
                    className={`flex ${isAI ? 'justify-start' : 'justify-end'}`}
                    style={{ 
                      animation: 'slideIn 0.4s ease-out',
                      animationFillMode: 'backwards',
                      animationDelay: `${Math.min(idx * 0.05, 0.3)}s`
                    }}
                  >
                    <div className={`max-w-[75%] ${isAI ? 'mr-auto' : 'ml-auto'}`}>
                      {/* Speaker Label */}
                      <div className={`text-xs font-semibold mb-1.5 flex items-center gap-2 ${isAI ? 'text-left' : 'text-right justify-end'}`}>
                        {isAI && <span className="w-2 h-2 bg-blue-500 rounded-full"></span>}
                        <span className="text-gray-700">{displayName}</span>
                        {displayRole && <span className="text-gray-400">• {displayRole}</span>}
                        {!isAI && <span className="w-2 h-2 bg-cyan-500 rounded-full"></span>}
                      </div>
                      
                      {/* Message Bubble */}
                      <div className={`p-4 rounded-2xl shadow-lg transition-all hover:shadow-xl ${
                        isAI 
                          ? 'bg-white/90 backdrop-blur-sm border border-blue-100 rounded-tl-sm' 
                          : 'bg-gradient-to-br from-blue-100/90 to-cyan-100/90 backdrop-blur-sm border border-blue-200 rounded-tr-sm'
                      }`}>
                        <p className="text-gray-800 leading-relaxed text-sm whitespace-pre-wrap">
                          {content}
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}

              {/* Typing indicator */}
              {isThinking && (
                <div className="flex justify-start" style={{ animation: 'slideIn 0.3s ease-out' }}>
                  <div className="max-w-[75%] mr-auto">
                    <div className="text-xs font-semibold text-gray-700 mb-1.5 flex items-center gap-2">
                      <span className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></span>
                      AI
                    </div>
                    <div className="p-4 rounded-2xl bg-white/90 backdrop-blur-sm border border-blue-100 rounded-tl-sm shadow-lg">
                      <div className="flex gap-1.5">
                        {[0, 1, 2].map(i => (
                          <div
                            key={i}
                            className="w-2 h-2 bg-blue-400 rounded-full"
                            style={{
                              animation: 'bounce 1.4s ease-in-out infinite',
                              animationDelay: `${i * 0.2}s`
                            }}
                          ></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PodcastHostUI;
