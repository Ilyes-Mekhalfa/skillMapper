import { useQuery } from '@tanstack/react-query';

import { analysisKeys, getAnalysis, getAnalysisResult } from '@/api/analyses';
import { isValidUuid } from '@/features/results/selectors';

export function useResults(id: string | undefined) {
  const valid = isValidUuid(id);

  const resultQuery = useQuery({
    queryKey: analysisKeys.result(id ?? ''),
    queryFn: () => getAnalysisResult(id as string),
    enabled: valid,
    staleTime: Infinity,
  });

  const analysisQuery = useQuery({
    queryKey: analysisKeys.detail(id ?? ''),
    queryFn: () => getAnalysis(id as string),
    enabled: valid,
  });

  return { resultQuery, analysisQuery, valid };
}
