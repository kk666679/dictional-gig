import { Check } from 'lucide-react';

const STEPS = ['Triage', 'Investigation', 'Escalation', 'SAR/STR Prep', 'Closed'];

interface Props {
  currentStep: number; // 0-indexed
}

export const WorkflowStepper = ({ currentStep }: Props) => {
  return (
    <div className="w-full bg-[#0A1428]/60 backdrop-blur-md border border-cyan-900/30 rounded-xl p-5">
      <div className="flex items-center justify-between relative">
        
        {/* Background Line */}
        <div className="absolute left-0 top-1/2 -translate-y-1/2 w-full h-0.5 bg-cyan-900/50 z-0"></div>
        
        {/* Active Progress Line */}
        <div 
          className="absolute left-0 top-1/2 -translate-y-1/2 h-0.5 bg-cyan-400 transition-all duration-700 ease-in-out z-0 shadow-[0_0_10px_#00E5FF]"
          style={{ width: `${(currentStep / (STEPS.length - 1)) * 100}%` }}
        ></div>

        {STEPS.map((step, idx) => {
          const isCompleted = idx < currentStep;
          const isActive = idx === currentStep;

          return (
            <div key={step} className="relative z-10 flex flex-col items-center gap-3">
              <div className={`
                w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-all duration-300
                ${isCompleted ? 'bg-cyan-400 border-cyan-400 text-[#050A15] shadow-[0_0_15px_#00E5FF]' : 
                  isActive ? 'bg-[#0A1428] border-cyan-400 text-cyan-400 ring-4 ring-cyan-400/20 shadow-[0_0_15px_rgba(6,182,212,0.5)]' : 
                  'bg-[#0A1428] border-cyan-900 text-gray-500'}
              `}>
                {isCompleted ? <Check size={14} /> : idx + 1}
              </div>
              <span className={`
                text-[10px] uppercase tracking-widest font-bold transition-colors
                ${isActive ? 'text-cyan-300 drop-shadow-[0_0_5px_#00E5FF]' : 
                  isCompleted ? 'text-cyan-500' : 'text-gray-500'}
              `}>
                {step}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
};
