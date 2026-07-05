import { Link } from "react-router-dom";
import { AuthLayout } from "@/components/auth/AuthLayout";
import { RegisterForm } from "@/components/auth/RegisterForm";
import { ROUTES } from "@/lib/constants";

export function RegisterPage() {
  return (
    <AuthLayout
      title="Create your account"
      subtitle="Set up your CampusOS workspace in under a minute."
      footer={
        <>
          Already have an account?{" "}
          <Link to={ROUTES.login} className="font-medium text-primary hover:underline">
            Sign in
          </Link>
        </>
      }
    >
      <RegisterForm />
    </AuthLayout>
  );
}
