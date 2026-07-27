import { Dashboard } from "@/components/dashboard";
import { launchProviders } from "@/lib/providers";

export default function Home() {
  return <Dashboard providers={launchProviders} />;
}
