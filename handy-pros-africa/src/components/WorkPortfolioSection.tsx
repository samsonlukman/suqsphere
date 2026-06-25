import { useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { suqsphereApi } from '@/integrations/suqsphere/client';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Loader2, Trash2, Upload, Video } from 'lucide-react';
import { toast } from 'sonner';

const MAX_PHOTOS = 10;
const MAX_VIDEOS = 2;

export function WorkPortfolioSection() {
  const qc = useQueryClient();
  const photoInputRef = useRef<HTMLInputElement>(null);
  const videoInputRef = useRef<HTMLInputElement>(null);
  const [videoUrl, setVideoUrl] = useState('');

  const { data: photos = [], isLoading: photosLoading } = useQuery({
    queryKey: ['workPhotos'],
    queryFn: () => suqsphereApi.listWorkPhotos(),
  });

  const { data: videos = [], isLoading: videosLoading } = useQuery({
    queryKey: ['workVideos'],
    queryFn: () => suqsphereApi.listWorkVideos(),
  });

  const uploadPhoto = useMutation({
    mutationFn: (file: File) => suqsphereApi.uploadWorkPhoto(file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['workPhotos'] });
      qc.invalidateQueries({ queryKey: ['artisanProfile'] });
      toast.success('Photo uploaded');
    },
    onError: (e: Error) => toast.error(e.message || 'Upload failed'),
  });

  const deletePhoto = useMutation({
    mutationFn: (id: number) => suqsphereApi.deleteWorkPhoto(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['workPhotos'] });
      toast.success('Photo removed');
    },
    onError: (e: Error) => toast.error(e.message || 'Delete failed'),
  });

  const uploadVideo = useMutation({
    mutationFn: (fd: FormData) => suqsphereApi.uploadWorkVideo(fd),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['workVideos'] });
      setVideoUrl('');
      toast.success('Video uploaded');
    },
    onError: (e: Error) => toast.error(e.message || 'Upload failed'),
  });

  const deleteVideo = useMutation({
    mutationFn: (id: number) => suqsphereApi.deleteWorkVideo(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['workVideos'] });
      toast.success('Video removed');
    },
    onError: (e: Error) => toast.error(e.message || 'Delete failed'),
  });

  const onPhotoPick = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (photos.length >= MAX_PHOTOS) {
      toast.error(`Maximum ${MAX_PHOTOS} photos allowed`);
      return;
    }
    uploadPhoto.mutate(file);
    e.target.value = '';
  };

  const onVideoFilePick = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (videos.length >= MAX_VIDEOS) {
      toast.error(`Maximum ${MAX_VIDEOS} videos allowed`);
      return;
    }
    const fd = new FormData();
    fd.append('video', file);
    uploadVideo.mutate(fd);
    e.target.value = '';
  };

  const submitVideoUrl = () => {
    if (videos.length >= MAX_VIDEOS) {
      toast.error(`Maximum ${MAX_VIDEOS} videos allowed`);
      return;
    }
    const url = videoUrl.trim();
    if (!url) return;
    const fd = new FormData();
    fd.append('video_url', url);
    uploadVideo.mutate(fd);
  };

  return (
    <div className="space-y-8">
      <div>
        <div className="flex items-center justify-between mb-3">
          <div>
            <Label>Work photos</Label>
            <p className="text-xs text-muted-foreground">{photos.length} / {MAX_PHOTOS}</p>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={photos.length >= MAX_PHOTOS || uploadPhoto.isPending}
            onClick={() => photoInputRef.current?.click()}
          >
            {uploadPhoto.isPending ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <Upload className="h-4 w-4 mr-1" />}
            Add photo
          </Button>
          <input ref={photoInputRef} type="file" accept="image/*" className="hidden" onChange={onPhotoPick} />
        </div>
        {photosLoading ? (
          <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
        ) : photos.length > 0 ? (
          <div className="grid grid-cols-3 sm:grid-cols-4 gap-2">
            {photos.map((p) => (
              <div key={p.id} className="relative aspect-square rounded-lg overflow-hidden bg-muted group">
                <img src={p.image_url} alt="" className="h-full w-full object-cover" />
                <button
                  type="button"
                  className="absolute top-1 right-1 p-1 rounded-full bg-destructive text-destructive-foreground opacity-0 group-hover:opacity-100 transition-opacity"
                  onClick={() => deletePhoto.mutate(p.id)}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Show clients examples of your work.</p>
        )}
      </div>

      <div>
        <div className="flex items-center justify-between mb-3">
          <div>
            <Label>Work videos</Label>
            <p className="text-xs text-muted-foreground">{videos.length} / {MAX_VIDEOS}</p>
          </div>
        </div>
        {videosLoading ? (
          <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
        ) : (
          <>
            {videos.length > 0 && (
              <div className="space-y-2 mb-4">
                {videos.map((v) => {
                  const src = v.video_url?.startsWith('http') ? v.video_url : v.video_play_url;
                  return (
                    <div key={v.id} className="flex items-center gap-3 p-2 rounded-lg border">
                      <Video className="h-5 w-5 text-muted-foreground shrink-0" />
                      {src ? (
                        <a href={src} target="_blank" rel="noreferrer" className="text-sm truncate flex-1 text-primary">
                          {v.title || 'Work video'}
                        </a>
                      ) : (
                        <span className="text-sm truncate flex-1">Work video</span>
                      )}
                      <Button type="button" variant="ghost" size="icon" onClick={() => deleteVideo.mutate(v.id)}>
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  );
                })}
              </div>
            )}
            {videos.length < MAX_VIDEOS && (
              <div className="flex flex-col sm:flex-row gap-2">
                <Input
                  placeholder="YouTube or video URL"
                  value={videoUrl}
                  onChange={(e) => setVideoUrl(e.target.value)}
                />
                <Button type="button" variant="secondary" onClick={submitVideoUrl} disabled={uploadVideo.isPending}>
                  Add URL
                </Button>
                <Button type="button" variant="outline" onClick={() => videoInputRef.current?.click()}>
                  Upload file
                </Button>
                <input ref={videoInputRef} type="file" accept="video/*" className="hidden" onChange={onVideoFilePick} />
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
