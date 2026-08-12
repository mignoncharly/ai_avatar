import { LucideIcon } from "lucide-react";

type Step = {
  id: number;
  label: string;
  icon: LucideIcon;
};

type OnboardingStepperProps = {
  currentStep: number;
  steps: Step[];
};

export function OnboardingStepper({ currentStep, steps }: OnboardingStepperProps) {
  // Map step to stepper segment (grouping 12 steps into 7 main categories for visual clarity)
  const getActiveSegment = () => {
    if (currentStep <= 1) return 1;
    if (currentStep === 2) return 2;
    if (currentStep === 3) return 3;
    if (currentStep === 4) return 4;
    if (currentStep === 5) return 5;
    if (currentStep === 6) return 6;
    return 7;
  };

  const activeSegment = getActiveSegment();

  return (
    <div className="flex items-center gap-1">
      {steps.map((step) => {
        const isCompleted = step.id < activeSegment;
        const isActive = step.id === activeSegment;
        
        return (
          <div key={step.id} className="flex items-center">
            <div 
              className={`flex h-8 w-8 items-center justify-center rounded-full transition-colors ${
                isCompleted 
                  ? "bg-teal-600 text-white" 
                  : isActive 
                    ? "bg-slate-900 text-white" 
                    : "bg-slate-100 text-slate-400"
              }`}
              title={step.label}
            >
              <step.icon size={16} />
            </div>
            {step.id < steps.length && (
              <div className={`h-0.5 w-4 mx-1 rounded-full ${isCompleted ? "bg-teal-600" : "bg-slate-200"}`} />
            )}
          </div>
        );
      })}
    </div>
  );
}
