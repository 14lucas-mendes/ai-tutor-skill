export { Rich } from "../style";

/** Text without backticks. */
export const plain = (text: string): string => text.split("`").join("");
