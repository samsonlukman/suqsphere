import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Shield, Phone, AlertTriangle, Info } from "lucide-react";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

interface SafetyTipsProps {
  variant?: "compact" | "full";
  className?: string;
}

export function SafetyTips({ variant = "compact", className }: SafetyTipsProps) {
  if (variant === "compact") {
    return (
      <Card className={className}>
        <CardContent className="p-4 space-y-3">
          <div className="flex items-center gap-2 text-sm font-medium text-foreground">
            <Shield className="h-4 w-4 text-primary" />
            Safety Tips
          </div>
          <ul className="space-y-2 text-xs text-muted-foreground">
            <li className="flex items-start gap-2">
              <span className="text-primary mt-0.5">•</span>
              Always verify the expert's identity before granting access
            </li>
            <li className="flex items-start gap-2">
              <span className="text-primary mt-0.5">•</span>
              Share your booking details with a trusted contact
            </li>
            <li className="flex items-start gap-2">
              <span className="text-primary mt-0.5">•</span>
              Use in-app payments only — never pay cash directly
            </li>
          </ul>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className={className}>
      <CardHeader className="pb-3">
        <CardTitle className="text-base flex items-center gap-2">
          <Shield className="h-5 w-5 text-primary" />
          Safety & Emergency
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Emergency Contact */}
        <div className="flex items-center gap-3 p-3 bg-destructive/10 rounded-lg">
          <div className="h-10 w-10 rounded-full bg-destructive/20 flex items-center justify-center">
            <Phone className="h-5 w-5 text-destructive" />
          </div>
          <div className="flex-1">
            <p className="text-sm font-medium text-foreground">Emergency</p>
            <p className="text-xs text-muted-foreground">Nigeria Emergency Line</p>
          </div>
          <Button size="sm" variant="destructive" asChild>
            <a href="tel:112">Call 112</a>
          </Button>
        </div>

        {/* Safety Tips Accordion */}
        <Accordion type="single" collapsible>
          <AccordionItem value="before">
            <AccordionTrigger className="text-sm">Before the job</AccordionTrigger>
            <AccordionContent>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li>✓ Verify the expert's profile and reviews</li>
                <li>✓ Confirm the expert's identity matches their profile</li>
                <li>✓ Share booking details with someone you trust</li>
                <li>✓ Ensure clear communication about job scope and pricing</li>
              </ul>
            </AccordionContent>
          </AccordionItem>
          <AccordionItem value="during">
            <AccordionTrigger className="text-sm">During the job</AccordionTrigger>
            <AccordionContent>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li>✓ Keep someone informed of the expert's presence</li>
                <li>✓ Use in-app chat for all job-related communication</li>
                <li>✓ Don't leave valuables unattended</li>
                <li>✓ Report any suspicious behavior immediately</li>
              </ul>
            </AccordionContent>
          </AccordionItem>
          <AccordionItem value="payment">
            <AccordionTrigger className="text-sm">Payment safety</AccordionTrigger>
            <AccordionContent>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li>✓ Only pay through the platform's escrow system</li>
                <li>✓ Never send money directly to the expert</li>
                <li>✓ SuqSphere admin pays the expert after verifying the job is complete</li>
                <li>✓ Contact support for any payment disputes</li>
              </ul>
            </AccordionContent>
          </AccordionItem>
        </Accordion>

        <div className="flex items-start gap-2 p-3 bg-muted rounded-lg">
          <Info className="h-4 w-4 text-primary mt-0.5" />
          <p className="text-xs text-muted-foreground">
            All experts on SuqSphere Hire go through a verification process. Look for the{" "}
            <span className="text-primary font-medium">✓ Verified</span> badge for extra assurance.
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
