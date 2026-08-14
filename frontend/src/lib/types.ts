/** Shared types mirroring the backend DTOs. Pure — no React. */

export interface Health {
  ok: boolean;
  spotify_ready: boolean;
  downloader_ready: boolean;
  spotdl_version: string | null;
  ffmpeg: boolean;
  cookies_present: boolean;
  reason: string | null;
}

export interface Song {
  url: string;
  name: string;
  artist: string;
  artists: string[];
  album: string;
  album_artist: string;
  cover_url: string | null;
  duration: number;
  year: number | null;
  explicit: boolean;
  genres: string[];
  track_number: number | null;
  tracks_count: number | null;
  popularity: number | null;
  isrc: string | null;
  list_name: string | null;
  list_position: number | null;
  downloaded: boolean;
}

export interface ResolveResp {
  query: string;
  count: number;
  songs: Song[];
}

export interface RecommendationSeed {
  title: string;
  artist: string;
  album: string;
  cover_url: string | null;
}

export interface RecommendationItem {
  kind: "song" | "artist" | "album";
  title: string;
  subtitle: string;
  cover_url: string | null;
  query: string;
}

export interface Recommendations {
  seed_title: string;
  seed_artist: string;
  songs: RecommendationItem[];
  artists: RecommendationItem[];
  albums: RecommendationItem[];
}

export interface JobSong {
  url: string;
  name: string;
  artist: string;
  cover_url: string | null;
  progress: number;
  status: string;
}

export interface Job {
  job_id: string;
  name: string | null;
  count: number;
  songs: JobSong[];
  status: string;
  result_ready: boolean;
}

export interface Settings {
  format: string;
  bitrate: string;
  threads: number;
  output_template: string;
  audio_providers: string[];
  lyrics_providers: string[];
  sponsor_block: boolean;
  generate_lrc: boolean;
  skip_explicit: boolean;
  overwrite: string;
}

export interface Options {
  format: string[];
  bitrate: string[];
  overwrite: string[];
  audio_providers: string[];
  lyrics_providers: string[];
}

export type SSEEvent =
  | { type: "hello" }
  | {
      type: "download_completed";
      url?: string | null;
      title?: string;
      artist?: string;
      album?: string;
      cover_url?: string | null;
    }
  | { type: "job_update"; job_id?: string; status?: string; result_ready?: boolean }
  | {
      type: "song_update";
      job_id?: string | null;
      url?: string | null;
      name?: string;
      artist?: string;
      cover_url?: string | null;
      progress?: number;
      status?: string;
    }
  | { type: string; [key: string]: unknown };
