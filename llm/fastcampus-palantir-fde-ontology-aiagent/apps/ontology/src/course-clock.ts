const OriginalDate = globalThis.Date;
const courseNow = process.env.COURSE_NOW;

if (courseNow) {
  const anchor = OriginalDate.parse(courseNow);
  if (Number.isNaN(anchor)) {
    throw new Error(`COURSE_NOW is not a valid date: ${courseNow}`);
  }

  const realStart = OriginalDate.now();

  class CourseDate extends OriginalDate {
    constructor(...args: any[]) {
      if (args.length === 0) super(CourseDate.now());
      else if (args.length === 1) super(args[0]);
      else if (args.length === 2) super(args[0], args[1]);
      else if (args.length === 3) super(args[0], args[1], args[2]);
      else if (args.length === 4) super(args[0], args[1], args[2], args[3]);
      else if (args.length === 5) super(args[0], args[1], args[2], args[3], args[4]);
      else if (args.length === 6) super(args[0], args[1], args[2], args[3], args[4], args[5]);
      else super(args[0], args[1], args[2], args[3], args[4], args[5], args[6]);
    }

    static now(): number {
      return anchor + (OriginalDate.now() - realStart);
    }
  }

  globalThis.Date = CourseDate as DateConstructor;
}
