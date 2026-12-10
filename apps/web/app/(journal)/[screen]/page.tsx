import { notFound } from "next/navigation";
import { Dashboard } from "@/components/dashboard";

const pages = { diet: "Diet", workouts: "Workouts", weight: "Weight", sleep: "Sleep" } as const;
export function generateStaticParams() {
  return Object.keys(pages).map((screen) => ({ screen }));
}

export default async function Page({ params }: { params: Promise<{ screen: string }> }) {
  const { screen } = await params;
  if (!Object.hasOwn(pages, screen)) notFound();
  return <Dashboard screen={pages[screen as keyof typeof pages]} />;
}
