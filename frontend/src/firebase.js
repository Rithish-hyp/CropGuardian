import { initializeApp } from "firebase/app";
import { getDatabase } from "firebase/database";

const firebaseConfig = {
    databaseURL: "https://smartcropprotection-3bd4c-default-rtdb.firebaseio.com/",
    projectId: "smartcropprotection-3bd4c",
};

const app = initializeApp(firebaseConfig);
export const db = getDatabase(app);
