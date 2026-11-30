export interface SessionActions {
  signIn(): Promise<void>;
  signOut(): Promise<void>;
  signOutEverywhere(): Promise<void>;
}
