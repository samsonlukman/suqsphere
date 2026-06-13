import { Stack } from "expo-router";
import { ArtisanProvider } from "@/features/artisan/auth/ArtisanProvider";
import { DemoHostProviders } from "@/providers/DemoHostProviders";

/**
 * Root layout — host change allowed: register `ArtisanProvider` inside your existing tree.
 * In production, replace `DemoHostProviders` with your real auth/theme/query providers.
 */
export default function RootLayout() {
  return (
    <DemoHostProviders>
      <ArtisanProvider>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="(tabs)" />
        </Stack>
      </ArtisanProvider>
    </DemoHostProviders>
  );
}
