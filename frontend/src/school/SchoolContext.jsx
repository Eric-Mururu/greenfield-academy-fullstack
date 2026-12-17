import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { apiFetch } from '../api/client';
const fallback = {
  name: 'Greenfield Academy',
  short_name: 'GREENFIELD',
  motto: 'CBC & INTERNATIONAL SCHOOL',
  address: '',
  phone: '',
  email: '',
  logo_url: null,
  primary_color: '#0f2544',
  current_academic_year: 2027,
  current_term: 'TERM_1',
};

const SchoolContext = createContext(fallback);

export function SchoolProvider({ children }) {
  const [school, setSchool] = useState(fallback);

  useEffect(() => {
    apiFetch('/school/', { auth: false })
      .then((data) => setSchool(data))
      .catch(() => setSchool(fallback));
  }, []);

  useEffect(() => {
    document.documentElement.style.setProperty('--school-primary', school.primary_color || fallback.primary_color);
  }, [school.primary_color]);

  const value = useMemo(() => school, [school]);
  return <SchoolContext.Provider value={value}>{children}</SchoolContext.Provider>;
}

export function useSchool() {
  return useContext(SchoolContext);
}
