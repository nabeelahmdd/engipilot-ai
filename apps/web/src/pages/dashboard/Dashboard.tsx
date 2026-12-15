const MODULES = [
  {
    title: "Products",
    description: "Manage your product catalog.",
    icon: "bi-box-seam",
  },
  {
    title: "Inventory",
    description: "Track and manage stock levels.",
    icon: "bi-boxes",
  },
  {
    title: "Orders",
    description: "Manage customer orders.",
    icon: "bi-cart3",
  },
  {
    title: "AI Assistant",
    description: "AI-powered commerce workflows.",
    icon: "bi-stars",
  },
];

export default function Dashboard() {
  return (
    <>
      <div className="cp-page-heading">
        <h1>Dashboard</h1>

        <p>Welcome to your commerce workspace.</p>
      </div>

      <div className="row g-3">
        {MODULES.map((module) => (
          <div className="col-12 col-sm-6 col-xl-3" key={module.title}>
            <section className="cp-module-card h-100">
              <div className="cp-module-icon">
                <i className={`bi ${module.icon}`} aria-hidden="true" />
              </div>

              <h2>{module.title}</h2>

              <p>{module.description}</p>

              <small className="text-body-secondary">Planned module</small>
            </section>
          </div>
        ))}
      </div>
    </>
  );
}
