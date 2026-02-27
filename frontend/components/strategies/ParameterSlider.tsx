'use client';
import { useState } from 'react';
import { Slider } from '@/components/ui/slider';
import { Input } from '@/components/ui/input';
import { cn } from '@/lib/utils';

interface ParameterSliderProps {
  label: string;
  description?: string;
  value: number;
  min: number;
  max: number;
  step: number;
  unit?: string;
  onChange: (val: number) => void;
  formatDisplay?: (val: number) => string;
}

export function ParameterSlider({
  label, description, value, min, max, step, unit = '',
  onChange, formatDisplay,
}: ParameterSliderProps) {
  const [localVal, setLocalVal] = useState(value);

  const display = formatDisplay ? formatDisplay(localVal) : `${localVal}${unit}`;

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-foreground">{label}</p>
          {description && <p className="text-xs text-muted-foreground">{description}</p>}
        </div>
        <div className="flex items-center gap-1">
          <Input
            type="number"
            value={localVal}
            min={min}
            max={max}
            step={step}
            onChange={(e) => {
              const v = parseFloat(e.target.value);
              if (!isNaN(v) && v >= min && v <= max) {
                setLocalVal(v);
                onChange(v);
              }
            }}
            className="w-20 h-7 text-xs text-right bg-background border-border"
          />
          {unit && <span className="text-xs text-muted-foreground">{unit}</span>}
        </div>
      </div>
      <div className="flex items-center gap-2">
        <span className="text-xs text-muted-foreground w-8 text-right">{min}{unit}</span>
        <Slider
          value={[localVal]}
          min={min}
          max={max}
          step={step}
          onValueChange={([v]) => {
            setLocalVal(v);
            onChange(v);
          }}
          className="flex-1"
        />
        <span className="text-xs text-muted-foreground w-8">{max}{unit}</span>
      </div>
    </div>
  );
}
