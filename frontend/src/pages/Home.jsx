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
} from 'lucide-react';

export default function Home() {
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

          <div className="programs-grid">
            <div className="program-card">
              <img src="https://images.unsplash.com/photo-1503676260728-1c00da094a0b?auto=format&fit=crop&w=500&q=80" alt="Early Years" />
              <div className="program-body">
                <h3>Early Years</h3>
                <p>A nurturing start for lifelong learners.</p>
                <span className="age-tag">Ages 3–5</span>
              </div>
            </div>

            <div className="program-card">
              <img src="https://images.unsplash.com/photo-1509062522246-3755977927d7?auto=format&fit=crop&w=500&q=80" alt="Primary School" />
              <div className="program-body">
                <h3>Primary School</h3>
                <p>Building strong foundations for the future.</p>
                <span className="age-tag">Grades 1–6</span>
              </div>
            </div>

            <div className="program-card">
              <img src="https://images.unsplash.com/photo-1532094349884-543bc11b234d?auto=format&fit=crop&w=500&q=80" alt="Secondary School" />
              <div className="program-body">
                <h3>Secondary School</h3>
                <p>Encouraging curiosity, leadership, and critical thinking.</p>
                <span className="age-tag">Grades 7–12</span>
              </div>
            </div>

            <div className="program-card">
              <img src="https://images.unsplash.com/photo-1526232761682-d26e03ac148e?auto=format&fit=crop&w=500&q=80" alt="Co-Curricular" />
              <div className="program-body">
                <h3>Co-Curricular</h3>
                <p>Explore sports, arts, and STEM beyond the classroom.</p>
                <span className="age-tag">Clubs &amp; Activities</span>
              </div>
            </div>
          </div>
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