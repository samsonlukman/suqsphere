import { useEffect, useMemo, useRef, useState } from 'react';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useCities, useCountries, useStates } from '@/hooks/useLocations';

export interface LocationValue {
  country: string;
  countryCode: string;
  state: string;
  stateCode: string;
  city: string;
}

interface LocationPickerProps {
  value: LocationValue;
  onChange: (value: LocationValue) => void;
  showHint?: boolean;
  defaultCountryCode?: string;
  autoDefaultCountry?: boolean;
}

export function LocationPicker({
  value,
  onChange,
  showHint = true,
  defaultCountryCode = 'NG',
  autoDefaultCountry = true,
}: LocationPickerProps) {
  const { data: countries = [], isLoading: countriesLoading } = useCountries();
  const countryCode = value.countryCode || defaultCountryCode;
  const { data: states = [] } = useStates(countryCode);
  const { data: cities = [], isLoading: citiesLoading } = useCities(value.stateCode || undefined, countryCode);
  const [stateCode, setStateCode] = useState(value.stateCode);
  const initializedCountry = useRef(false);

  useEffect(() => {
    if (!autoDefaultCountry || initializedCountry.current || value.countryCode || !countries.length) return;
    if (!defaultCountryCode) return;
    const match = countries.find((c) => c.code === defaultCountryCode)
      || countries.find((c) => c.name === 'Nigeria');
    if (match) {
      initializedCountry.current = true;
      onChange({
        ...value,
        country: match.name,
        countryCode: match.code,
      });
    }
  }, [autoDefaultCountry, countries, defaultCountryCode, onChange, value]);

  useEffect(() => {
    if (value.stateCode) {
      setStateCode(value.stateCode);
      return;
    }
    if (value.state) {
      const match = states.find(
        (s) => s.name === value.state || s.code === value.state,
      );
      if (match) setStateCode(match.code);
    }
  }, [value.state, value.stateCode, states]);

  const countryName = useMemo(() => {
    const match = countries.find((c) => c.code === countryCode);
    return match?.name || value.country;
  }, [countryCode, countries, value.country]);

  const stateName = useMemo(() => {
    const match = states.find((s) => s.code === stateCode);
    return match?.name || value.state;
  }, [stateCode, states, value.state]);

  const handleCountryChange = (code: string) => {
    const match = countries.find((c) => c.code === code);
    setStateCode('');
    onChange({
      country: match?.name || code,
      countryCode: code,
      state: '',
      stateCode: '',
      city: '',
    });
  };

  const handleStateChange = (code: string) => {
    const match = states.find((s) => s.code === code);
    setStateCode(code);
    onChange({
      country: countryName,
      countryCode,
      state: match?.name || code,
      stateCode: code,
      city: '',
    });
  };

  const handleCityChange = (city: string) => {
    onChange({
      country: countryName,
      countryCode,
      state: stateName,
      stateCode: stateCode || value.stateCode,
      city,
    });
  };

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Label>Country</Label>
        <Select
          value={countryCode || undefined}
          onValueChange={handleCountryChange}
          disabled={countriesLoading}
        >
          <SelectTrigger>
            <SelectValue placeholder={countriesLoading ? 'Loading countries…' : 'Select country'} />
          </SelectTrigger>
          <SelectContent className="max-h-72">
            {countries.map((c) => (
              <SelectItem key={c.code} value={c.code}>{c.name}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label>State / Province</Label>
          <Select
            value={stateCode || undefined}
            onValueChange={handleStateChange}
            disabled={!countryCode}
          >
            <SelectTrigger>
              <SelectValue placeholder="Select state" />
            </SelectTrigger>
            <SelectContent className="max-h-72">
              {states.map((s) => (
                <SelectItem key={s.code} value={s.code}>{s.name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-2">
          <Label>City</Label>
          <Select
            value={value.city || undefined}
            onValueChange={handleCityChange}
            disabled={!stateCode || citiesLoading}
          >
            <SelectTrigger>
              <SelectValue placeholder={citiesLoading ? 'Loading cities…' : 'Select city'} />
            </SelectTrigger>
            <SelectContent className="max-h-72">
              {cities.map((c) => (
                <SelectItem key={c.code} value={c.name}>{c.name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
      {showHint && (
        <p className="text-xs text-muted-foreground">
          Choose your country, then state and city. Market and Artisans features are available in Nigeria for now.
        </p>
      )}
    </div>
  );
}
