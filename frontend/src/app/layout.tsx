import "./globals.css";

export const metadata = {
  title: "VulnScope",
  description: "Security Assessment Dashboard",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
