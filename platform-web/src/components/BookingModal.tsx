import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Calendar } from "@/components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useAuth } from "@/hooks/useAuth";
import { useNigeriaServiceGate } from "@/hooks/useNigeriaServiceGate";
import { suqsphereApi } from "@/integrations/suqsphere/client";
import { toast } from "sonner";
import { CalendarIcon, Loader2, MapPin, Shield } from "lucide-react";
import { format } from "date-fns";
import { cn } from "@/lib/utils";
import { nigerianStates, lagosAreas } from "@/lib/constants";

interface BookingModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  expert: {
    id: string;
    name: string;
    categoryId: string;
    categoryName: string;
  };
}

export function BookingModal({ open, onOpenChange, expert }: BookingModalProps) {
  const { user, profile } = useAuth();
  const { blockIfNeeded, allowed: nigeriaAllowed, message: nigeriaMessage } = useNigeriaServiceGate();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [date, setDate] = useState<Date | undefined>();
  const [time, setTime] = useState("");
  const [state, setState] = useState(profile?.state || "Lagos");
  const [area, setArea] = useState(profile?.area || "");
  const [address, setAddress] = useState("");

  const timeSlots = [
    "08:00", "09:00", "10:00", "11:00", "12:00",
    "13:00", "14:00", "15:00", "16:00", "17:00", "18:00"
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!user) {
      toast.error("Please login to book an expert");
      navigate("/login");
      return;
    }

    if (blockIfNeeded()) return;

    if (!title || !description) {
      toast.error("Please fill in all required fields");
      return;
    }

    setLoading(true);

    try {
      const gig = await suqsphereApi.bookExpert({
        expert_user_id: Number(expert.id),
        skill_id: Number(expert.categoryId),
        title,
        description,
        scheduled_date: date ? format(date, "yyyy-MM-dd") : undefined,
        scheduled_time: time || undefined,
        state,
        city: state,
        area,
        address,
        policy_accepted: true,
      });

      toast.success("Booking request sent successfully!");
      onOpenChange(false);
      navigate(`/jobs/${gig.id}`);
    } catch (error: any) {
      console.error("Booking error:", error);
      toast.error(error.message || "Failed to send booking request");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Book {expert.name}</DialogTitle>
          <DialogDescription>
            Send a booking request for {expert.categoryName} services
          </DialogDescription>
        </DialogHeader>

        {!nigeriaAllowed && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
            {nigeriaMessage}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4 mt-4">
          {/* Job Title */}
          <div className="space-y-2">
            <Label htmlFor="title">What do you need done? *</Label>
            <Input
              id="title"
              placeholder="e.g., Fix leaking bathroom pipe"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
          </div>

          {/* Description */}
          <div className="space-y-2">
            <Label htmlFor="description">Describe the job in detail *</Label>
            <Textarea
              id="description"
              placeholder="Provide more details about what needs to be done, any specific requirements, etc."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={4}
              required
            />
          </div>

          {/* Date & Time */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Preferred Date</Label>
              <Popover>
                <PopoverTrigger asChild>
                  <Button
                    variant="outline"
                    className={cn(
                      "w-full justify-start text-left font-normal",
                      !date && "text-muted-foreground"
                    )}
                  >
                    <CalendarIcon className="mr-2 h-4 w-4" />
                    {date ? format(date, "PPP") : "Pick a date"}
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-auto p-0" align="start">
                  <Calendar
                    mode="single"
                    selected={date}
                    onSelect={setDate}
                    disabled={(date) => date < new Date()}
                    initialFocus
                  />
                </PopoverContent>
              </Popover>
            </div>

            <div className="space-y-2">
              <Label>Preferred Time</Label>
              <Select value={time} onValueChange={setTime}>
                <SelectTrigger>
                  <SelectValue placeholder="Select time" />
                </SelectTrigger>
                <SelectContent>
                  {timeSlots.map((slot) => (
                    <SelectItem key={slot} value={slot}>
                      {slot}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Location */}
          <div className="space-y-4">
            <Label className="flex items-center gap-2">
              <MapPin className="h-4 w-4" />
              Job Location
            </Label>
            
            <div className="grid grid-cols-2 gap-4">
              <Select value={state} onValueChange={setState}>
                <SelectTrigger>
                  <SelectValue placeholder="State" />
                </SelectTrigger>
                <SelectContent>
                  {nigerianStates.map((s) => (
                    <SelectItem key={s} value={s}>{s}</SelectItem>
                  ))}
                </SelectContent>
              </Select>

              {state === "Lagos" ? (
                <Select value={area} onValueChange={setArea}>
                  <SelectTrigger>
                    <SelectValue placeholder="Area" />
                  </SelectTrigger>
                  <SelectContent>
                    {lagosAreas.map((a) => (
                      <SelectItem key={a} value={a}>{a}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              ) : (
                <Input
                  placeholder="Area/City"
                  value={area}
                  onChange={(e) => setArea(e.target.value)}
                />
              )}
            </div>

            <Input
              placeholder="Full address (optional)"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
            />
          </div>

          {/* Safety Reminder */}
          <div className="flex items-start gap-2 p-3 bg-primary/5 rounded-lg border border-primary/20">
            <Shield className="h-4 w-4 text-primary mt-0.5 flex-shrink-0" />
            <div className="text-xs text-muted-foreground">
              <p className="font-medium text-foreground mb-1">Your safety matters</p>
              <p>Share your booking details with someone you trust. Only pay through the platform.</p>
            </div>
          </div>

          <DialogFooter className="gap-2 sm:gap-0">
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={loading || !nigeriaAllowed}>
              {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Send Request
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
