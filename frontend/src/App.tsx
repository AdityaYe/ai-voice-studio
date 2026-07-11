import { useState } from "react";
import SubtitleMode from "./features/subtitle";
import ScriptMode from "./features/script";
import SystemInfo from "./components/SystemInfo";
import SystemFooter from "./components/SystemFooter";
import AppHeader from "./components/AppHeader";
import AppModeToggle from "./components/AppModeToggle";
import AppAudioResult from "./components/AppAudioResult";
import { VoicesManagementModal } from "./components/VoicesManagement";
import { useGlobalContext } from "./context/GlobalContext";

function App() {
  const { appMode, setAppMode, systemInfo, isProcessing, audioUrl } =
    useGlobalContext();
  const [showSystemInfo, setShowSystemInfo] = useState(false);
  const [showVoicesModal, setShowVoicesModal] = useState(false);

  return (
    <div className="min-h-screen bg-slate-900 text-slate-50 flex flex-col items-center py-12 px-4 selection:bg-blue-500/30">
      
      <SystemInfo
        isOpen={showSystemInfo}
        onClose={() => setShowSystemInfo(false)}
      />

      
      <VoicesManagementModal
        isOpen={showVoicesModal}
        onClose={() => setShowVoicesModal(false)}
      />

      
      <AppHeader
        onShowSystemInfo={() => setShowSystemInfo(true)}
        onShowVoiceLibrary={() => setShowVoicesModal(true)}
      />

      
      <div className="glass-panel w-full max-w-4xl rounded-2xl p-6 md:p-8 relative overflow-hidden">
        
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-blue-500/10 rounded-full blur-3xl -z-10" />
        <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-indigo-500/10 rounded-full blur-3xl -z-10" />

        
        <AppModeToggle mode={appMode} setMode={setAppMode} />

        
        <div className="relative z-10 animate-fade-in">
          {appMode === "subtitle" ? <SubtitleMode /> : <ScriptMode />}
        </div>
      </div>

      
      <AppAudioResult audioUrl={audioUrl} isProcessing={isProcessing} />

      
      <SystemFooter systemInfo={systemInfo} />
    </div>
  );
}

export default App;
