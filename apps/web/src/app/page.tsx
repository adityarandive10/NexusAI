"use client";

import { useState, type ReactNode } from "react";

type IconName =
  | "grid"
  | "file"
  | "chat"
  | "layers"
  | "workflow"
  | "settings"
  | "search"
  | "bell"
  | "plus"
  | "arrow"
  | "upload"
  | "clock"
  | "check"
  | "more"
  | "folder"
  | "sparkles"
  | "chevron"
  | "activity"
  | "users"
  | "book"
  | "menu"
  | "close";

function Icon({
  name,
  size = 18,
}: {
  name: IconName;
  size?: number;
}) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
  };

  const icons: Record<IconName, ReactNode> = {
    grid: (
      <>
        <rect x="3" y="3" width="7" height="7" rx="1.5" />
        <rect x="14" y="3" width="7" height="7" rx="1.5" />
        <rect x="3" y="14" width="7" height="7" rx="1.5" />
        <rect x="14" y="14" width="7" height="7" rx="1.5" />
      </>
    ),
    file: (
      <>
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <path d="M14 2v6h6" />
        <path d="M8 13h8M8 17h8" />
      </>
    ),
    chat: (
      <>
        <path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5 9 9 0 0 1-4-.9L3 21l1.9-4.9a9 9 0 0 1-.9-4A8.5 8.5 0 0 1 12.5 3H13a8.5 8.5 0 0 1 8 8.5Z" />
        <path d="M8 10h8M8 14h5" />
      </>
    ),
    layers: (
      <>
        <path d="m12 3 9 5-9 5-9-5 9-5Z" />
        <path d="m3 12 9 5 9-5" />
        <path d="m3 16 9 5 9-5" />
      </>
    ),
    workflow: (
      <>
        <rect x="3" y="3" width="6" height="6" rx="1" />
        <rect x="15" y="15" width="6" height="6" rx="1" />
        <rect x="15" y="3" width="6" height="6" rx="1" />
        <path d="M9 6h6M18 9v6M6 9v6h9" />
      </>
    ),
    settings: (
      <>
        <circle cx="12" cy="12" r="3" />
        <path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.7a8 8 0 0 1-1.5.9l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.5-.9l-1.7.7-1.4-2.4 1.4-1.1a7 7 0 0 1 0-1.8L6.9 12l1.4-2.4 1.7.7a8 8 0 0 1 1.5-.9l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.5.9l1.7-.7 1.4 2.4-1.4 1.1a7 7 0 0 1-.1 1.9Z" />
      </>
    ),
    search: (
      <>
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-4-4" />
      </>
    ),
    bell: (
      <>
        <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
        <path d="M10 21h4" />
      </>
    ),
    plus: <path d="M12 5v14M5 12h14" />,
    arrow: <path d="M5 12h14m-6-6 6 6-6 6" />,
    upload: (
      <>
        <path d="M12 16V4" />
        <path d="m7 9 5-5 5 5" />
        <path d="M4 20h16" />
      </>
    ),
    clock: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7v5l3 2" />
      </>
    ),
    check: <path d="m5 12 4 4L19 6" />,
    more: (
      <>
        <circle cx="5" cy="12" r="1" />
        <circle cx="12" cy="12" r="1" />
        <circle cx="19" cy="12" r="1" />
      </>
    ),
    folder: (
      <>
        <path d="M3 5a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
      </>
    ),
    sparkles: (
      <>
        <path d="m12 3 1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5z" />
        <path d="m19 16 .7 2.3L22 19l-2.3.7L19 22l-.7-2.3L16 19l2.3-.7z" />
        <path d="m5 3 .5 1.5L7 5l-1.5.5L5 7l-.5-1.5L3 5l1.5-.5z" />
      </>
    ),
    chevron: <path d="m9 18 6-6-6-6" />,
    activity: (
      <>
        <path d="M3 12h4l3-8 4 16 3-8h4" />
      </>
    ),
    users: (
      <>
        <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
        <circle cx="9" cy="7" r="4" />
        <path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8" />
      </>
    ),
    book: (
      <>
        <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z" />
      </>
    ),
    menu: (
      <>
        <path d="M4 6h16M4 12h16M4 18h16" />
      </>
    ),
    close: <path d="m18 6-12 12M6 6l12 12" />,
  };

  return <svg {...common}>{icons[name]}</svg>;
}

const navigation = [
  { label: "Dashboard", icon: "grid" as IconName, href: "#dashboard" },
  { label: "Documents", icon: "file" as IconName, href: "#documents" },
  { label: "AI Assistant", icon: "chat" as IconName, href: "#assistant" },
  { label: "Knowledge Base", icon: "layers" as IconName, href: "#knowledge" },
  { label: "Workflows", icon: "workflow" as IconName, href: "#workflows" },
];

const documents = [
  {
    name: "Product Strategy 2026.pdf",
    type: "PDF",
    size: "2.4 MB",
    status: "Completed",
    date: "Today, 10:42 AM",
    color: "pdf",
    initials: "PDF",
  },
  {
    name: "Engineering Handbook.docx",
    type: "DOCX",
    size: "1.8 MB",
    status: "Completed",
    date: "Today, 9:18 AM",
    color: "doc",
    initials: "DOC",
  },
  {
    name: "Q3 Financial Report.pdf",
    type: "PDF",
    size: "4.1 MB",
    status: "Processing",
    date: "Yesterday",
    color: "pdf",
    initials: "PDF",
  },
  {
    name: "Customer Research.txt",
    type: "TXT",
    size: "42 KB",
    status: "Completed",
    date: "Yesterday",
    color: "txt",
    initials: "TXT",
  },
];

export default function Home() {
  const [activeNav, setActiveNav] = useState("Dashboard");
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  const filteredDocuments = documents.filter((document) =>
    document.name.toLowerCase().includes(searchQuery.toLowerCase()),
  );

  return (
    <div className="nexus-app">
      {mobileSidebarOpen && (
        <button
          className="mobile-overlay"
          onClick={() => setMobileSidebarOpen(false)}
          aria-label="Close navigation"
        />
      )}

      <aside className={`sidebar ${mobileSidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">
            <span />
            <span />
            <span />
            <span />
          </div>
          <span className="brand-name">nexus<span>ai</span></span>
        </div>

        <div className="workspace-switcher">
          <div className="workspace-avatar">A</div>
          <div className="workspace-info">
            <strong>Acme Workspace</strong>
            <span>Free plan</span>
          </div>
          <Icon name="chevron" size={15} />
        </div>

        <div className="nav-section-label">WORKSPACE</div>

        <nav className="sidebar-nav">
          {navigation.map((item) => (
            <button
              key={item.label}
              className={`nav-item ${activeNav === item.label ? "nav-active" : ""}`}
              onClick={() => {
                setActiveNav(item.label);
                setMobileSidebarOpen(false);
              }}
            >
              <Icon name={item.icon} size={18} />
              <span>{item.label}</span>
              {item.label === "Documents" && (
                <span className="nav-count">12</span>
              )}
            </button>
          ))}
        </nav>

        <div className="nav-section-label nav-section-bottom">PREFERENCES</div>

        <nav className="sidebar-nav">
          <button
            className={`nav-item ${activeNav === "Settings" ? "nav-active" : ""}`}
            onClick={() => setActiveNav("Settings")}
          >
            <Icon name="settings" size={18} />
            <span>Settings</span>
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="upgrade-card">
            <div className="upgrade-icon">
              <Icon name="sparkles" size={17} />
            </div>
            <strong>Unlock more with Nexus</strong>
            <p>Upgrade your workspace to get more AI capabilities.</p>
            <button className="upgrade-button">
              Explore plans <Icon name="arrow" size={14} />
            </button>
          </div>

          <div className="user-profile">
            <div className="profile-avatar">AR</div>
            <div className="profile-info">
              <strong>Aditya Randive</strong>
              <span>Workspace Admin</span>
            </div>
            <button className="icon-button profile-more" aria-label="Profile options">
              <Icon name="more" size={18} />
            </button>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button
            className="icon-button mobile-menu"
            onClick={() => setMobileSidebarOpen(true)}
            aria-label="Open navigation"
          >
            <Icon name="menu" size={20} />
          </button>

          <div className="breadcrumb">
            <span>Workspace</span>
            <Icon name="chevron" size={14} />
            <strong>{activeNav}</strong>
          </div>

          <div className="topbar-actions">
            <div className="search-box">
              <Icon name="search" size={17} />
              <input
                type="search"
                placeholder="Search anything..."
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
              />
              <kbd>⌘ K</kbd>
            </div>

            <button className="icon-button notification-button" aria-label="Notifications">
              <Icon name="bell" size={18} />
              <span className="notification-dot" />
            </button>

            <div className="topbar-avatar">AR</div>
          </div>
        </header>

        <div className="dashboard-content" id="dashboard">
          <div className="welcome-row">
            <div>
              <div className="eyebrow">
                <span className="eyebrow-dot" />
                YOUR WORKSPACE
              </div>
              <h1>Good morning, Aditya <span>👋</span></h1>
              <p className="welcome-subtitle">
                Everything you need to work smarter, in one place.
              </p>
            </div>

            <button className="primary-button">
              <Icon name="plus" size={17} />
              New document
            </button>
          </div>

          <section className="stats-grid">
            <StatCard
              label="Total documents"
              value="128"
              change="+12 this week"
              icon="file"
              accent="blue"
            />
            <StatCard
              label="Knowledge sources"
              value="24"
              change="Across 6 workspaces"
              icon="layers"
              accent="purple"
            />
            <StatCard
              label="AI conversations"
              value="86"
              change="+18% this month"
              icon="chat"
              accent="green"
            />
            <StatCard
              label="Active workflows"
              value="8"
              change="3 running today"
              icon="workflow"
              accent="orange"
            />
          </section>

          <section className="quick-actions-section">
            <div className="section-heading">
              <div>
                <h2>Quick actions</h2>
                <p>Get started with your most common tasks</p>
              </div>
            </div>

            <div className="quick-actions-grid">
              <QuickAction
                icon="upload"
                title="Upload documents"
                description="Add files to your knowledge base"
                color="blue"
              />
              <QuickAction
                icon="chat"
                title="Ask AI Assistant"
                description="Get answers from your knowledge"
                color="purple"
              />
              <QuickAction
                icon="workflow"
                title="Create workflow"
                description="Automate your repetitive tasks"
                color="orange"
              />
            </div>
          </section>

          <section className="content-grid">
            <div className="documents-panel" id="documents">
              <div className="section-heading panel-heading">
                <div>
                  <h2>Recent documents</h2>
                  <p>Your latest files and their processing status</p>
                </div>
                <button className="text-button">
                  View all <Icon name="arrow" size={14} />
                </button>
              </div>

              <div className="document-table">
                <div className="document-table-header">
                  <span>DOCUMENT</span>
                  <span>STATUS</span>
                  <span>DATE</span>
                  <span />
                </div>

                {filteredDocuments.map((document) => (
                  <div className="document-row" key={document.name}>
                    <div className="document-info">
                      <div className={`document-icon ${document.color}`}>
                        {document.initials}
                      </div>
                      <div>
                        <strong>{document.name}</strong>
                        <span>{document.type} · {document.size}</span>
                      </div>
                    </div>

                    <div>
                      <span
                        className={`status-badge ${
                          document.status === "Completed"
                            ? "status-completed"
                            : "status-processing"
                        }`}
                      >
                        {document.status === "Completed" ? (
                          <Icon name="check" size={12} />
                        ) : (
                          <Icon name="clock" size={12} />
                        )}
                        {document.status}
                      </span>
                    </div>

                    <span className="document-date">{document.date}</span>

                    <button className="icon-button document-more" aria-label="Document options">
                      <Icon name="more" size={17} />
                    </button>
                  </div>
                ))}

                {filteredDocuments.length === 0 && (
                  <div className="empty-search">
                    No documents found matching &quot;{searchQuery}&quot;
                  </div>
                )}
              </div>
            </div>

            <div className="activity-panel">
              <div className="section-heading panel-heading">
                <div>
                  <h2>Recent activity</h2>
                  <p>What&apos;s happening in your workspace</p>
                </div>
              </div>

              <div className="activity-list">
                <ActivityItem
                  icon="upload"
                  color="blue"
                  title="Document uploaded"
                  description="Product Strategy 2026.pdf"
                  time="10 minutes ago"
                />
                <ActivityItem
                  icon="chat"
                  color="purple"
                  title="AI conversation"
                  description="Marketing strategy analysis"
                  time="32 minutes ago"
                />
                <ActivityItem
                  icon="check"
                  color="green"
                  title="Processing completed"
                  description="Engineering Handbook.docx"
                  time="1 hour ago"
                />
                <ActivityItem
                  icon="workflow"
                  color="orange"
                  title="Workflow executed"
                  description="Weekly report automation"
                  time="3 hours ago"
                />
              </div>

              <button className="activity-view-all">
                View activity history <Icon name="arrow" size={14} />
              </button>
            </div>
          </section>

          <section className="ai-banner">
            <div className="ai-banner-icon">
              <Icon name="sparkles" size={23} />
            </div>
            <div className="ai-banner-content">
              <h2>Your knowledge. Your AI. Your advantage.</h2>
              <p>
                Ask questions across your documents, uncover insights, and turn
                information into action.
              </p>
            </div>
            <button className="ai-banner-button">
              Explore AI Assistant <Icon name="arrow" size={15} />
            </button>
          </section>

          <footer className="dashboard-footer">
            <span>© 2026 NexusAI</span>
            <span>Built for teams that think forward.</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

function StatCard({
  label,
  value,
  change,
  icon,
  accent,
}: {
  label: string;
  value: string;
  change: string;
  icon: IconName;
  accent: string;
}) {
  return (
    <div className="stat-card">
      <div className="stat-card-top">
        <span>{label}</span>
        <div className={`stat-icon ${accent}`}>
          <Icon name={icon} size={18} />
        </div>
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-change">{change}</div>
    </div>
  );
}

function QuickAction({
  icon,
  title,
  description,
  color,
}: {
  icon: IconName;
  title: string;
  description: string;
  color: string;
}) {
  return (
    <button className="quick-action-card">
      <div className={`quick-action-icon ${color}`}>
        <Icon name={icon} size={19} />
      </div>
      <div className="quick-action-content">
        <strong>{title}</strong>
        <span>{description}</span>
      </div>
      <Icon name="arrow" size={16} />
    </button>
  );
}

function ActivityItem({
  icon,
  color,
  title,
  description,
  time,
}: {
  icon: IconName;
  color: string;
  title: string;
  description: string;
  time: string;
}) {
  return (
    <div className="activity-item">
      <div className={`activity-icon ${color}`}>
        <Icon name={icon} size={15} />
      </div>
      <div className="activity-content">
        <strong>{title}</strong>
        <span>{description}</span>
        <small>{time}</small>
      </div>
    </div>
  );
}