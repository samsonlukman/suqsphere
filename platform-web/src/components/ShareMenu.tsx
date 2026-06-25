import { Link2, Share2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { copyToClipboard, canNativeShare } from '@/lib/share';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';

interface ShareMenuProps {
  url: string;
  title: string;
  /** Optional message for native share; copy link always uses url only. */
  text?: string;
  /** Stop card/parent click when used inside clickable rows. */
  stopPropagation?: boolean;
  variant?: 'icon' | 'outline-icon';
  className?: string;
  align?: 'start' | 'center' | 'end';
}

export function ShareMenu({
  url,
  title,
  text,
  stopPropagation = false,
  variant = 'icon',
  className,
  align = 'end',
}: ShareMenuProps) {
  const shareData: ShareData = { title, text: text ?? title, url };
  const showNativeShare = canNativeShare(shareData);

  const wrapEvent = (e: React.MouseEvent) => {
    if (stopPropagation) e.stopPropagation();
  };

  const handleCopyLink = async (e: React.MouseEvent) => {
    wrapEvent(e);
    const ok = await copyToClipboard(url);
    if (ok) toast.success('Link copied to clipboard');
    else toast.error('Could not copy link');
  };

  const handleNativeShare = async (e: React.MouseEvent) => {
    wrapEvent(e);
    try {
      await navigator.share(shareData);
    } catch (err) {
      if (err instanceof Error && err.name === 'AbortError') return;
      const ok = await copyToClipboard(url);
      if (ok) toast.success('Link copied to clipboard');
    }
  };

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          type="button"
          variant={variant === 'outline-icon' ? 'outline' : 'secondary'}
          size="icon"
          className={cn(variant === 'icon' && 'rounded-full', className)}
          aria-label="Share"
          onClick={wrapEvent}
        >
          <Share2 className="h-4 w-4" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align={align} onClick={wrapEvent}>
        <DropdownMenuItem onClick={handleCopyLink}>
          <Link2 className="mr-2 h-4 w-4" />
          Copy link
        </DropdownMenuItem>
        {showNativeShare && (
          <DropdownMenuItem onClick={handleNativeShare}>
            <Share2 className="mr-2 h-4 w-4" />
            Share…
          </DropdownMenuItem>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
