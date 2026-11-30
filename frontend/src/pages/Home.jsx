import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Award,
  GraduationCap,
  Users,
  Lightbulb,
  Globe,
  School,
  Trophy,
  ArrowRight,
  Calendar,
} from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';

function formatDisplayDate(dateString) {
  if (!dateString) return '';
  const parsed = new Date(dateString);
  if (Number.isNaN(parsed.getTime())) return dateString;
  return parsed.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export default function Home() {
  const [programs, setPrograms] = useState([]);
  const [loadingPrograms, setLoadingPrograms] = useState(true);
  const [programsError, setProgramsError] = useState('');

  const [announcements, setAnnouncements] = useState([]);
  const [loadingAnnouncements, setLoadingAnnouncements] = useState(true);
  const [announcementsError, setAnnouncementsError] = useState('');

  useEffect(() => {
    let isMounted = true;

    async function fetchPrograms() {
      try {
        const response = await fetch(`${API_BASE}/programs/`);
        if (!response.ok) {
          throw new Error('Failed to load programs');
        }
        const payload = await response.json();
        if (isMounted) {
          setPrograms(Array.isArray(payload.data) ? payload.data : []);
        }
      } catch (err) {
        if (isMounted) {
          setProgramsError('Unable to load programs right now.');
        }
      } finally {
        if (isMounted) {
          setLoadingPrograms(false);
        }
      }
    }

    async function fetchAnnouncements() {
      try {
        const response = await fetch(`${API_BASE}/announcements/`);
        if (!response.ok) {
          throw new Error('Failed to load announcements');
        }
        const payload = await response.json();
        if (isMounted) {
          setAnnouncements(Array.isArray(payload.data) ? payload.data : []);
        }
      } catch (err) {
        if (isMounted) {
          setAnnouncementsError('Unable to load announcements right now.');
        }
      } finally {
        if (isMounted) {
          setLoadingAnnouncements(false);
        }
      }
    }

    fetchPrograms();
    fetchAnnouncements();

    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <div className="home-page">
      {/* Hero Section */}
      <section className="hero-section">
        <div className="container hero-grid">
          <div className="hero-content">
            <h1 className="hero-title">
              Inspiring Minds.<br />
              <span className="text-gold">Shaping Futures.</span>
            </h1>
            <p className="hero-subtitle">
              A nurturing environment where students learn, grow, and thrive to become tomorrow&apos;s leaders.
            </p>
            <div className="hero-actions">
              <Link to="/about" className="btn btn-navy icon-text">
                DISCOVER OUR SCHOOL <ArrowRight size={15} />
              </Link>
              <Link to="/contact" className="btn btn-outline">BOOK A VISIT</Link>
            </div>
          </div>

          <div className="hero-visual">
            {/* Two students in a classroom */}
            <img
              src="https://images.unsplash.com/photo-1536337005238-94b997371b40?q=80&w=869&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D"
              alt="Students smiling in a classroom"
              className="hero-img"
            />
            <div className="legacy-badge">
              <Award className="badge-icon" size={28} />
              <div>
                <small>A Legacy of</small>
                <strong>Excellence</strong>
                <span>Since 1998</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Navy Core Pillars Strip */}
      <section className="pillars-bar">
        <div className="container pillars-grid">
          <div className="pillar-item">
            <span className="pillar-icon">
              <GraduationCap size={22} />
            </span>
            <div>
              <h4>Holistic Education</h4>
              <p>Nurturing academic, emotional &amp; social growth.</p>
            </div>
          </div>
          <div className="pillar-item">
            <span className="pillar-icon">
              <Users size={22} />
            </span>
            <div>
              <h4>Expert Educators</h4>
              <p>Passionate teachers dedicated to excellence.</p>
            </div>
          </div>
          <div className="pillar-item">
            <span className="pillar-icon">
              <Lightbulb size={22} />
            </span>
            <div>
              <h4>Innovative Learning</h4>
              <p>Modern facilities &amp; creative teaching methods.</p>
            </div>
          </div>
          <div className="pillar-item">
            <span className="pillar-icon">
              <Globe size={22} />
            </span>
            <div>
              <h4>Global Perspective</h4>
              <p>Preparing students for a global future.</p>
            </div>
          </div>
        </div>
      </section>

      {/* About & Stats Section */}
      <section className="section about-preview">
        <div className="container about-grid">
          <div className="about-text">
            <span className="eyebrow">ABOUT OUR SCHOOL</span>
            <h2 className="section-title">
              Excellence in Education<br />Character for Life
            </h2>
            <p>
              At Greenfield Academy, we believe in developing curious minds, strong values,
              and confident individuals ready to make a difference in the world.
            </p>
            <Link to="/about" className="btn btn-navy icon-text">
              LEARN MORE ABOUT US <ArrowRight size={15} />
            </Link>

            <div className="mini-stats">
              <div><strong>25+</strong><span>Years of Excellence</span></div>
              <div><strong>1,500+</strong><span>Happy Students</span></div>
              <div><strong>100+</strong><span>Awards Won</span></div>
            </div>
          </div>

          <div className="about-media">
            <img
              src="https://images.unsplash.com/photo-1562774053-701939374585?auto=format&fit=crop&w=800&q=80"
              alt="Greenfield Academy Campus"
              className="campus-img"
            />
          </div>

          <div className="stat-cards-stack">
            <div className="stat-card">
              <School className="stat-icon" size={24} />
              <div>
                <strong>15:1</strong>
                <span>Student-Teacher Ratio</span>
              </div>
            </div>
            <div className="stat-card">
              <Trophy className="stat-icon" size={24} />
              <div>
                <strong>30+</strong>
                <span>Clubs &amp; Activities</span>
              </div>
            </div>
            <div className="stat-card">
              <Globe className="stat-icon" size={24} />
              <div>
                <strong>20+</strong>
                <span>Nationalities Represented</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Academics / Programs Section */}
      <section className="section programs-section">
        <div className="container">
          <div className="section-header center">
            <span className="eyebrow">ACADEMICS</span>
            <h2 className="section-title">Discover Our Programs</h2>
            <p>A comprehensive curriculum designed to inspire and challenge every learner.</p>
          </div>

          {loadingPrograms && (
            <p className="center">Loading programs...</p>
          )}

          {!loadingPrograms && programsError && (
            <p className="center">{programsError}</p>
          )}

          {!loadingPrograms && !programsError && (
            <div className="programs-grid">
              {programs.map((program) => (
                <div className="program-card" key={program.id}>
                  <img src={program.image_url} alt={program.title} />
                  <div className="program-body">
                    <h3>{program.title}</h3>
                    <p>{program.description}</p>
                    <span className="age-tag">{program.age_group}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* News & Upcoming Events Section */}
      <section className="section announcements-section">
        <div className="container">
          <div className="section-header center">
            <span className="eyebrow">CAMPUS UPDATES</span>
            <h2 className="section-title">News &amp; Upcoming Events</h2>
            <p>Stay informed about admissions timelines, academic milestones, and upcoming school events.</p>
          </div>

          {loadingAnnouncements && (
            <p className="center">Loading updates...</p>
          )}

          {!loadingAnnouncements && announcementsError && (
            <p className="center">{announcementsError}</p>
          )}

          {!loadingAnnouncements && !announcementsError && announcements.length === 0 && (
            <p className="center">No announcements published at the moment.</p>
          )}

          {!loadingAnnouncements && !announcementsError && announcements.length > 0 && (
            <div className="announcements-grid">
              {announcements.map((item) => {
                const displayDate = formatDisplayDate(item.event_date || item.published_at);
                return (
                  <article className={`announcement-card ${item.category}`} key={item.id}>
                    <div className="announcement-meta">
                      <span className="announcement-badge">{item.category_display}</span>
                      {displayDate && (
                        <span className="announcement-date">
                          <Calendar size={14} />
                          {displayDate}
                        </span>
                      )}
                    </div>
                    <h3>{item.title}</h3>
                    <p>{item.summary}</p>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      </section>

      {/* Admissions Callout Banner */}
      <section className="section admissions-banner">
        <div className="container admissions-grid">
          <img
            src="https://images.unsplash.com/photo-1509062522246-3755977927d7?auto=format&fit=crop&w=800&q=80"
            alt="Students smiling and learning together"
            className="admissions-img"
          />
          <div className="admissions-content">
            <span className="eyebrow">ADMISSIONS</span>
            <h2 className="section-title">Begin Your Journey Toward a Bright Future</h2>
            <p>
              Join a community where your child will be inspired, supported, and empowered to achieve their dreams.
            </p>
            <div className="hero-actions">
              <Link to="/contact" className="btn btn-gold icon-text">
                APPLY NOW <ArrowRight size={15} />
              </Link>
              <Link to="/contact" className="btn btn-outline">SCHEDULE A TOUR</Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}