import { Link } from "react-router-dom";
import { AuthLayout } from "@/components/auth/AuthLayout";
import { LoginForm } from "@/components/auth/LoginForm";
import { ROUTES } from "@/lib/constants";

export function LoginPage() {
  return (
    <AuthLayout
      title="Sign in to CampusOS"
      subtitle="Enter your credentials to access your workspace."
      footer={
        <>
          Don't have an account?{" "}
          <Link to={ROUTES.register} className="font-medium text-primary hover:underline">
            Create one
          </Link>
        </>
      }
    >
      <LoginForm />
    </AuthLayout>
  );
}
