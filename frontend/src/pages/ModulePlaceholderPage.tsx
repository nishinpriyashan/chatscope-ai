import { Link } from "react-router-dom";
import { ArrowLeft, Layers } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface ModulePlaceholderPageProps {
  title: string;
  phase: number;
  description: string;
  capabilities: string[];
}

export function ModulePlaceholderPage({
  title,
  phase,
  description,
  capabilities,
}: ModulePlaceholderPageProps) {
  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-white">{title}</h1>
            <Badge variant="default">Scheduled: Phase {phase}</Badge>
          </div>
          <p className="text-sm text-slate-400 mt-1">{description}</p>
        </div>

        <Link to="/dashboard">
          <Button variant="secondary" size="sm">
            <ArrowLeft className="h-4 w-4" />
            Back to Dashboard
          </Button>
        </Link>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Layers className="h-5 w-5 text-[#21B8FF]" />
            Planned Real-Data Pipeline
          </CardTitle>
          <CardDescription>
            Per project engineering rules, no mocked or hardcoded analytics are shown prior to backend implementation.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="space-y-2 text-sm text-slate-300">
            {capabilities.map((cap) => (
              <li key={cap} className="flex items-start gap-2.5">
                <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-[#7C5CFC] shrink-0" />
                <span>{cap}</span>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
