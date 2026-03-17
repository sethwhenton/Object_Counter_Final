import { useState } from "react";
import { useNavigate } from "react-router";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { authService } from "../services/auth";
import { toast } from "sonner";

export function Welcome() {
  const [username, setUsername] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isExistingUser, setIsExistingUser] = useState(false);
  const navigate = useNavigate();

  const handleContinue = async () => {
    if (!username.trim()) {
      toast.error("Please enter a username");
      return;
    }

    setIsLoading(true);
    try {
      const user = await authService.loginOrCreate(username.trim());
      // Backend auto-creates on first login — we can't tell new vs returning
      // from the response alone, so we just greet them
      toast.success(`Welcome, ${user.username}!`);
      navigate("/app");
    } catch (error: any) {
      const msg = error?.response?.data?.detail ?? error?.message ?? "Could not connect to server";
      toast.error(msg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center space-y-4">
          <div className="mx-auto w-14 h-14 bg-blue-900 rounded-lg flex items-center justify-center">
            <svg className="w-8 h-8 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </div>
          <CardTitle className="text-3xl">Smart Object Counter</CardTitle>
          <CardDescription className="text-base">
            AI-powered object counting and model training
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-4">
            <div className="space-y-2">
              <label htmlFor="username" className="text-sm font-medium">
                {isExistingUser ? "Enter your username" : "Create a unique username"}
              </label>
              <Input
                id="username"
                type="text"
                placeholder="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && !isLoading && handleContinue()}
                className="text-base"
                disabled={isLoading}
              />
            </div>

            <Button
              onClick={handleContinue}
              className="w-full bg-blue-900 hover:bg-blue-800"
              size="lg"
              disabled={isLoading}
            >
              {isLoading ? "Connecting..." : "Continue"}
            </Button>
          </div>

          <div className="text-center">
            <button
              onClick={() => setIsExistingUser(!isExistingUser)}
              className="text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              {isExistingUser
                ? "Don't have an account? Create one"
                : "Already have an account? Sign in"}
            </button>
          </div>

          <div className="pt-4 border-t space-y-2">
            <h3 className="font-medium text-sm">Features:</h3>
            <ul className="text-sm text-muted-foreground space-y-1">
              <li>• Upload images and count objects</li>
              <li>• Train custom AI models</li>
              <li>• Track your counting history</li>
              <li>• Zero-shot and few-shot detection</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}