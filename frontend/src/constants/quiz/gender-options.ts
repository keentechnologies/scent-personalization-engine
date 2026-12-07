export const genderQuestions = [
  {
    key: "masculine_score",
    question: "Masculine preference",
  },
  {
    key: "feminine_score",
    question: "Feminine preference",
  },
  {
    key: "unisex_score",
    question: "Unisex preference",
  },
] as const;

export const genderOptions = [
  {
    label: "Yes",
    value: 1,
  },
  {
    label: "I do not mind",
    value: 0.5,
  },
  {
    label: "No",
    value: 0,
  },
] as const;
