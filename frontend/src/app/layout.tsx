import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'DeepCode Studio | Autonomous AI Native IDE',
  description: 'Production-grade AI Native Integrated Development Environment powered by LangGraph Deep Agents',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-background text-textPrimary antialiased">{children}</body>
    </html>
  );
}
