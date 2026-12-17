import { Link } from 'react-router-dom';
import {
  Award,
  BookOpen,
  Compass,
  HeartHandshake,
  ShieldCheck,
  Sparkles,
  Users,
  ArrowRight,
} from 'lucide-react';
import { useEffect } from 'react';
import { useSchool } from '../school/SchoolContext';

const CORE_VALUES = [
  {
    icon: BookOpen,
    title: 'Academic Rigor',
    description:
      'Structured, inquiry-led instruction across Pre-Primary, Primary, and Junior Secondary levels.',
  },
  {
    icon: ShieldCheck,
    title: 'Integrity & Character',
    description:
      'Modeling honesty, personal responsibility, and respect in every classroom and co-curricular activity.',
  },
  {
    icon: Sparkles,
    title: 'Innovation & Curiosity',
    description:
      'Hands-on STEM labs, digital literacy, and creative arts that turn curiosity into practical problem-solving.',
  },
  {
    icon: HeartHandshake,
    title: 'Inclusive Community',
    description:
      'Strong parent-teacher partnerships ensuring every learner feels known, supported, and challenged.',
  },
];

export default function About() {
  const school = useSchool();
  useEffect(() => { document.title = `About ${school.name}`; }, [school.name]);
  return (
    <div className="about-page">
      {/* Page Header */}
      <section className="page">
        <div className="contact-header">
          <span className="eyebrow">OUR STORY &amp; HERITAGE</span>
          <h1>About {school.name}</h1>
          <p>
            Founded in 1998, {school.name} nurtures critical thinking, moral integrity,
            and lifelong curiosity in a supportive learning community.
          </p>
        </div>

        {/* Campus Story & Key Metrics */}
        <div className="container about-grid" style={{ marginTop: '2.5rem' }}>
          <div className="about-text">
            <span className="eyebrow">WHO WE ARE</span>
            <h2 className="section-title">
              Shaping Confident Learners Since 1998
            </h2>
            <p>
              What began as a small neighborhood primary school has grown into a vibrant
              learning institution serving over 1,500 students. Our educators blend strong
              foundational literacy and numeracy with modern STEM, arts, and leadership
              programs.
            </p>
            <p style={{ marginTop: '0.85rem' }}>
              With an average 15:1 student-teacher ratio, every child receives individualized
              guidance to discover their strengths and thrive academically and socially.
            </p>

            <div className="mini-stats">
              <div><strong>1998</strong><span>Year Founded</span></div>
              <div><strong>1,500+</strong><span>Active Learners</span></div>
              <div><strong>98%</strong><span>Transition Rate</span></div>
            </div>
          </div>

          <div className="about-media">
            <img
              src="https://images.unsplash.com/photo-1562774053-701939374585?auto=format&fit=crop&w=800&q=80"
              alt={`${school.name} Campus`}
              className="campus-img"
            />
          </div>

          <div className="stat-cards-stack">
            <div className="stat-card">
              <Award className="stat-icon" size={24} />
              <div>
                <strong>25+ Years</strong>
                <span>Academic Excellence</span>
              </div>
            </div>
            <div className="stat-card">
              <Users className="stat-icon" size={24} />
              <div>
                <strong>15:1</strong>
                <span>Student-Teacher Ratio</span>
              </div>
            </div>
            <div className="stat-card">
              <Compass className="stat-icon" size={24} />
              <div>
                <strong>PP1 – Grade 9</strong>
                <span>Complete Learning Pathway</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Mission, Vision & Core Values */}
      <section className="section announcements-section">
        <div className="container">
          <div className="section-header center">
            <span className="eyebrow">PURPOSE &amp; PRINCIPLES</span>
            <h2 className="section-title">Mission, Vision &amp; Core Values</h2>
            <p>
              Every lesson, mentorship session, and campus activity is anchored in our shared
              commitment to holistic student development.
            </p>
          </div>

          <div className="announcements-grid">
            <article className="announcement-card">
              <div className="announcement-meta">
                <span className="announcement-badge">Our Mission</span>
              </div>
              <h3>Equip Every Learner to Thrive</h3>
              <p>
                To deliver an engaging, well-rounded education that equips every learner with
                the knowledge, critical thinking skills, and ethical grounding needed to
                succeed in a changing world.
              </p>
            </article>

            <article className="announcement-card event">
              <div className="announcement-meta">
                <span className="announcement-badge">Our Vision</span>
              </div>
              <h3>A Benchmark for Holistic Excellence</h3>
              <p>
                To be a leading center of educational innovation where curious minds grow into
                compassionate, principled leaders who positively impact their communities.
              </p>
            </article>
          </div>

          <div className="announcements-grid" style={{ marginTop: '1.5rem' }}>
            {CORE_VALUES.map((item) => {
              const IconComponent = item.icon;
              return (
                <article className="announcement-card" key={item.title}>
                  <div className="announcement-meta">
                    <span className="announcement-badge">Core Value</span>
                    <IconComponent size={18} className="stat-icon" />
                  </div>
                  <h3>{item.title}</h3>
                  <p>{item.description}</p>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      {/* Call to Action */}
      <section className="section">
        <div className="container" style={{ textAlign: 'center', maxWidth: '720px' }}>
          <span className="eyebrow">NEXT STEPS</span>
          <h2 className="section-title">Experience {school.name} in Person</h2>
          <p style={{ margin: '0.75rem 0 1.75rem', color: 'var(--text-muted)' }}>
            Explore our classrooms, meet our faculty, or start your child&apos;s admissions
            application online today.
          </p>
          <div className="hero-actions" style={{ justifyContent: 'center' }}>
            <Link to="/admissions" className="btn btn-gold icon-text">
              APPLY FOR ADMISSION <ArrowRight size={15} />
            </Link>
            <Link to="/contact" className="btn btn-navy">
              SCHEDULE A CAMPUS VISIT
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}