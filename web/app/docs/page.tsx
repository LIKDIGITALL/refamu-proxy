'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';

interface DocHeading {
  level: number;
  text: string;
  anchor: string;
}

interface DocItem {
  slug: string;
  title: string;
  headings: DocHeading[];
}

interface DocContent {
  slug: string;
  title: string;
  content: string;
  headings: DocHeading[];
}

export default function DocsPage() {
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [currentDoc, setCurrentDoc] = useState<DocContent | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<DocItem[]>([]);

  // Fetch docs structure
  useEffect(() => {
    fetch('/api/v2/docs/')
      .then(res => res.json())
      .then(data => {
        if (data.success) {
          setDocs(data.data);
        }
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  // Fetch doc content
  const fetchDoc = (slug: string) => {
    setLoading(true);
    fetch(`/api/v2/docs/${slug}`)
      .then(res => res.json())
      .then(data => {
        if (data.success) {
          setCurrentDoc(data.data);
        }
        setLoading(false);
      })
      .catch(err => {
        setError(err.message);
        setLoading(false);
      });
  };

  // Search docs
  const searchDocs = async (query: string) => {
    if (query.length < 2) {
      setSearchResults([]);
      return;
    }
    const res = await fetch(`/api/v2/docs/search?q=${encodeURIComponent(query)}`);
    const data = await res.json();
    if (data.success) {
      setSearchResults(data.data);
    }
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      if (searchQuery) {
        searchDocs(searchQuery);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  // Simple markdown to HTML conversion
  const renderMarkdown = (content: string) => {
    let html = content
      // Headers
      .replace(/^### (.*$)/gim, '<h3 id="$1">$1</h3>')
      .replace(/^## (.*$)/gim, '<h2 id="$1">$1</h2>')
      .replace(/^# (.*$)/gim, '<h1 id="$1">$1</h1>')
      // Bold
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      // Italic
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      // Code blocks
      .replace(/```(\w+)?\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
      // Inline code
      .replace(/`(.*?)`/g, '<code>$1</code>')
      // Links
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" class="text-blue-600 hover:underline">$1</a>')
      // Lists
      .replace(/^\- (.*$)/gim, '<li>$1</li>')
      .replace(/^(\d+)\. (.*$)/gim, '<li>$2</li>')
      // Line breaks
      .replace(/\n\n/g, '</p><p>')
      .replace(/\n/g, '<br/>');

    return `<p>${html}</p>`;
  };

  if (loading && docs.length === 0) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-lg">Chargement...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/admin" className="text-gray-500 hover:text-gray-700">
              ← Retour
            </Link>
            <h1 className="text-2xl font-bold text-gray-900">Documentation REFAMU</h1>
          </div>
          <div className="relative">
            <input
              type="text"
              placeholder="Rechercher..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-64 px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            {searchResults.length > 0 && (
              <div className="absolute right-0 mt-2 w-80 bg-white border rounded-lg shadow-lg z-10">
                {searchResults.map((result) => (
                  <button
                    key={result.slug}
                    onClick={() => {
                      fetchDoc(result.slug);
                      setSearchQuery('');
                      setSearchResults([]);
                    }}
                    className="w-full px-4 py-2 text-left hover:bg-gray-100 border-b last:border-b-0"
                  >
                    <div className="font-medium">{result.title}</div>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 py-6 flex gap-6">
        {/* Sidebar */}
        <aside className="w-64 flex-shrink-0">
          <nav className="bg-white rounded-lg shadow p-4">
            <h3 className="font-semibold text-gray-700 mb-3">Sections</h3>
            <ul className="space-y-1">
              {docs.map((doc) => (
                <li key={doc.slug}>
                  <button
                    onClick={() => fetchDoc(doc.slug)}
                    className={`w-full text-left px-3 py-2 rounded ${
                      currentDoc?.slug === doc.slug
                        ? 'bg-blue-100 text-blue-700'
                        : 'text-gray-600 hover:bg-gray-100'
                    }`}
                  >
                    {doc.title}
                  </button>
                </li>
              ))}
            </ul>
          </nav>
        </aside>

        {/* Main content */}
        <main className="flex-1">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-4">
              {error}
            </div>
          )}

          {loading ? (
            <div className="text-center py-12">
              <div className="text-gray-500">Chargement...</div>
            </div>
          ) : currentDoc ? (
            <div className="bg-white rounded-lg shadow p-6">
              {/* Table of contents */}
              {currentDoc.headings.length > 0 && (
                <div className="mb-6 pb-6 border-b">
                  <h4 className="text-sm font-semibold text-gray-500 mb-2">Dans cette page</h4>
                  <ul className="space-y-1 text-sm">
                    {currentDoc.headings
                      .filter(h => h.level <= 3)
                      .map((heading, i) => (
                        <li key={i} style={{ paddingLeft: `${(heading.level - 1) * 12}px` }}>
                          <a
                            href={`#${heading.anchor}`}
                            className="text-blue-600 hover:underline"
                          >
                            {heading.text}
                          </a>
                        </li>
                      ))}
                  </ul>
                </div>
              )}

              {/* Content */}
              <div
                className="prose max-w-none"
                dangerouslySetInnerHTML={{ __html: renderMarkdown(currentDoc.content) }}
              />
            </div>
          ) : (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-bold mb-4">Bienvenue dans la documentation REFAMU</h2>
              <p className="text-gray-600 mb-4">
                Sélectionnez une section dans le menu de gauche pour commencer.
              </p>
              <div className="grid grid-cols-2 gap-4 mt-6">
                {docs.slice(0, 4).map((doc) => (
                  <button
                    key={doc.slug}
                    onClick={() => fetchDoc(doc.slug)}
                    className="p-4 border rounded-lg hover:border-blue-500 hover:shadow-md transition text-left"
                  >
                    <h3 className="font-semibold">{doc.title}</h3>
                  </button>
                ))}
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
