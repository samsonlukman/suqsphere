import { Redirect } from "expo-router";

/** Sends users to the main tab shell. */
export default function Index() {
  return <Redirect href="/(tabs)/artisan" />;
}
