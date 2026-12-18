import { JoinFlow } from "@/components/student/JoinFlow";

export const metadata = {
  title: "Student Access — PRITHVIX",
};

export default function StudentJoinPage() {
  return <JoinFlow redirectTo="/student/dashboard" ctaLabel="Enter my learning space →" />;
}
