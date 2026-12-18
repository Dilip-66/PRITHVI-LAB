import { redirect } from "next/navigation";

// Pure redirect segment — nothing for instant-navigation validation to prove.
export const instant = false;

export default function TeacherIndex() {
  redirect("/teacher/dashboard");
}
