import { notFound } from "next/navigation";
import { Dashboard } from "@/components/dashboard";

const pages = { diet: "Diet", workouts: "Workouts", weight: "Weight", sleep: "Sleep" } as const;
type ScreenParams = { params: Promise<{ screen: string }> };

export async function generateMetadata({ params }: ScreenParams) {
  const { screen } = await params;
  if (!Object.hasOwn(pages, screen)) notFound();
  return { title: pages[screen as keyof typeof pages] };
}

export function generateStaticParams() {
  return Object.keys(pages).map((screen) => ({ screen }));
}

export default async function Page({ params }: ScreenParams) {
  const { screen } = await params;
  if (!Object.hasOwn(pages, screen)) notFound();
  return <Dashboard screen={pages[screen as keyof typeof pages]} />;
}
